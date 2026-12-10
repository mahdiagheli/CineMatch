
import torch
import pytest
from torch.utils.data import DataLoader

from cinematch.data import load_processed
from cinematch.datasets import TrainPairDataset
from cinematch.models.wide_deep import WideDeepModel


@pytest.fixture(scope="module")
def data():
    return load_processed()


@pytest.fixture(scope="module")
def model(data):
    return WideDeepModel(
        genre_matrix=data.G,
        embedding_dim=32,
        demographic_embedding_dim=8,
        hidden_dims=(256, 128),
        dropout=0.2,
    )


def test_dataset_model_integration(data, model):
    dataset = TrainPairDataset(data, seed=42)
    dataset.set_epoch(0)

    loader = DataLoader(
        dataset,
        batch_size=128,
        shuffle=True,
        num_workers=0,
    )

    batch = next(iter(loader))
    logits = model(batch)

    assert logits.shape == (128,)
    assert torch.isfinite(logits).all()

    labels = batch["label"].float()
    criterion = torch.nn.BCEWithLogitsLoss()
    loss = criterion(logits, labels)

    assert torch.isfinite(loss)

    loss.backward()

    gradients = [
        parameter.grad
        for parameter in model.parameters()
        if parameter.requires_grad and parameter.grad is not None
    ]

    assert gradients
    assert all(torch.isfinite(grad).all() for grad in gradients)


def test_padding_is_zero(model):
    assert torch.all(model.movie_embedding.weight[0] == 0)
    assert torch.all(model.movie_bias.weight[0] == 0)


def test_empty_fav(model):
    batch = {
        "age_idx": torch.tensor([2]),
        "gender_idx": torch.tensor([1]),
        "occ_idx": torch.tensor([4]),
        "fav_idx": torch.zeros((1, 20), dtype=torch.long),
        "candidate_idx": torch.tensor([50]),
    }

    logits = model(batch)

    assert logits.shape == (1,)
    assert torch.isfinite(logits).all()
