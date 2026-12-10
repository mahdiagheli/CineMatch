
from __future__ import annotations

import torch
import torch.nn as nn

class WideDeepModel(nn.Module):

    def __init__(
        self,
        genre_matrix: torch.Tensor,
        n_age: int = 7,
        n_gender: int = 2,
        n_occupations: int = 21,
        embedding_dim: int = 32,
        demographic_embedding_dim: int = 8,
        hidden_dims: tuple[int, ...] = (256, 128),
        dropout: float = 0.2,
    ) -> None:
        super().__init__()

        genre_matrix = torch.as_tensor(
            genre_matrix,
            dtype=torch.float32,
        )

        if genre_matrix.ndim != 2:
            raise ValueError("genre_matrix must be 2D.")

        if genre_matrix.shape[0] < 2:
            raise ValueError("genre_matrix must include padding and movies.")

        if not torch.all(genre_matrix[0] == 0):
            raise ValueError("Padding genre features must be zero.")

        if not hidden_dims or any(dim <= 0 for dim in hidden_dims):
            raise ValueError("hidden_dims must contain positive dimensions.")

        if min(n_age, n_gender, n_occupations) <= 0:
            raise ValueError("Demographic vocabulary sizes must be positive.")

        if embedding_dim <= 0 or demographic_embedding_dim <= 0:
            raise ValueError("Embedding dimensions must be positive.")

        if not 0 <= dropout < 1:
            raise ValueError("dropout must be in [0, 1).")

  
        self.n_movies = genre_matrix.shape[0] - 1
        self.n_genres = genre_matrix.shape[1]

        self.n_age = n_age
        self.n_gender = n_gender
        self.n_occupations = n_occupations


        self.register_buffer("genre_matrix", genre_matrix)

        self.age_embedding = nn.Embedding(
            n_age,
            demographic_embedding_dim,
        )

        self.gender_embedding = nn.Embedding(
            n_gender,
            demographic_embedding_dim,
        )

        self.occupation_embedding = nn.Embedding(
            n_occupations,
            demographic_embedding_dim,
        )

        self.movie_embedding = nn.Embedding(
            self.n_movies + 1,
            embedding_dim,
            padding_idx=0,
        )


        deep_input_dim = (
            3 * demographic_embedding_dim
            + 2 * embedding_dim
            + 2 * self.n_genres
        )

        layers: list[nn.Module] = []
        previous_dim = deep_input_dim

        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(previous_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
            ])

            previous_dim = hidden_dim

        self.deep_mlp = nn.Sequential(*layers)
        self.deep_output = nn.Linear(previous_dim, 1)



        self.age_bias = nn.Embedding(n_age, 1)
        self.gender_bias = nn.Embedding(n_gender, 1)
        self.occupation_bias = nn.Embedding(n_occupations, 1)

        self.movie_bias = nn.Embedding(
            self.n_movies + 1,
            1,
            padding_idx=0,
        )

        self.candidate_genre_weights = nn.Parameter(
            torch.zeros(self.n_genres)
        )

        self.favorite_genre_weights = nn.Parameter(
            torch.zeros(self.n_genres)
        )

        self.genre_match_weights = nn.Parameter(
            torch.zeros(self.n_genres)
        )

        self.age_genre_weights = nn.Parameter(
            torch.zeros(n_age, self.n_genres)
        )

        self.gender_genre_weights = nn.Parameter(
            torch.zeros(n_gender, self.n_genres)
        )

        self.occupation_genre_weights = nn.Parameter(
            torch.zeros(n_occupations, self.n_genres)
        )

        self.wide_bias = nn.Parameter(torch.zeros(1))

        self._initialize_weights()

    def _initialize_weights(self) -> None:


        for embedding in (
            self.age_embedding,
            self.gender_embedding,
            self.occupation_embedding,
            self.movie_embedding,
        ):
            nn.init.normal_(
                embedding.weight,
                mean=0.0,
                std=0.02,
            )

        with torch.no_grad():
            self.movie_embedding.weight[0].zero_()


        for embedding in (
            self.age_bias,
            self.gender_bias,
            self.occupation_bias,
            self.movie_bias,
        ):
            nn.init.zeros_(embedding.weight)

        with torch.no_grad():
            self.movie_bias.weight[0].zero_()


        for module in self.deep_mlp.modules():
            if isinstance(module, nn.Linear):
                nn.init.kaiming_normal_(
                    module.weight,
                    nonlinearity="relu",
                )
                nn.init.zeros_(module.bias)

        nn.init.xavier_uniform_(self.deep_output.weight)
        nn.init.zeros_(self.deep_output.bias)

    def _get_genres(
        self,
        movie_indices: torch.Tensor,
    ) -> torch.Tensor:
        return self.genre_matrix[movie_indices]


    def _pool_favorites(
        self,
        fav_idx: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:

        mask = fav_idx.ne(0).unsqueeze(-1)

        fav_embeddings = self.movie_embedding(fav_idx)
        fav_genres = self._get_genres(fav_idx)

        mask_float = mask.to(fav_embeddings.dtype)

        count = mask_float.sum(dim=1).clamp(min=1.0)

        pooled_embeddings = (
            fav_embeddings * mask_float
        ).sum(dim=1) / count

        pooled_genres = (
            fav_genres * mask_float
        ).sum(dim=1) / count

        return pooled_embeddings, pooled_genres

    def _wide_forward(
        self,
        age_idx: torch.Tensor,
        gender_idx: torch.Tensor,
        occ_idx: torch.Tensor,
        candidate_idx: torch.Tensor,
        candidate_genres: torch.Tensor,
        favorite_genres: torch.Tensor,
    ) -> torch.Tensor:

        score = (
            self.wide_bias
            + self.age_bias(age_idx).squeeze(-1)
            + self.gender_bias(gender_idx).squeeze(-1)
            + self.occupation_bias(occ_idx).squeeze(-1)
            + self.movie_bias(candidate_idx).squeeze(-1)
        )
        score = score + (
            candidate_genres * self.candidate_genre_weights
        ).sum(dim=-1)

        score = score + (
            favorite_genres * self.favorite_genre_weights
        ).sum(dim=-1)
        score = score + (
            candidate_genres
            * favorite_genres
            * self.genre_match_weights
        ).sum(dim=-1)
        score = score + (
            candidate_genres * self.age_genre_weights[age_idx]
        ).sum(dim=-1)
        score = score + (
            candidate_genres * self.gender_genre_weights[gender_idx]
        ).sum(dim=-1)

        score = score + (
            candidate_genres * self.occupation_genre_weights[occ_idx]
        ).sum(dim=-1)

        return score

    def forward(
        self,
        batch: dict[str, torch.Tensor],
    ) -> torch.Tensor:

        age_idx = batch["age_idx"].long()
        gender_idx = batch["gender_idx"].long()
        occ_idx = batch["occ_idx"].long()

        fav_idx = batch["fav_idx"].long()
        candidate_idx = batch["candidate_idx"].long()

        if torch.any((candidate_idx <= 0) | (candidate_idx > self.n_movies)):
            raise ValueError("candidate_idx contains invalid movie indices.")

        if torch.any((fav_idx < 0) | (fav_idx > self.n_movies)):
            raise ValueError("fav_idx contains invalid movie indices.")

        candidate_genres = self._get_genres(candidate_idx)
        favorite_embeddings, favorite_genres = (
            self._pool_favorites(fav_idx)
        )

        age_emb = self.age_embedding(age_idx)
        gender_emb = self.gender_embedding(gender_idx)
        occupation_emb = self.occupation_embedding(occ_idx)

        candidate_emb = self.movie_embedding(candidate_idx)
        deep_features = torch.cat(
            [
                age_emb,
                gender_emb,
                occupation_emb,
                candidate_emb,
                favorite_embeddings,
                candidate_genres,
                favorite_genres,
            ],
            dim=-1,
        )

        deep_hidden = self.deep_mlp(deep_features)
        deep_score = self.deep_output(deep_hidden).squeeze(-1)
        wide_score = self._wide_forward(
            age_idx=age_idx,
            gender_idx=gender_idx,
            occ_idx=occ_idx,
            candidate_idx=candidate_idx,
            candidate_genres=candidate_genres,
            favorite_genres=favorite_genres,
        )

        return wide_score + deep_score
