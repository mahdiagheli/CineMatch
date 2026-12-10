
from pathlib import Path
import sys

import numpy as np
import torch
from torchview import draw_graph

# --------------------------------------------------
# Project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SRC_DIR = PROJECT_ROOT / "src"
CHECKPOINT_PATH = PROJECT_ROOT / "artifacts" / "best_model.pt"
GENRE_MATRIX_PATH = (
    PROJECT_ROOT / "data" / "processed" / "movie_genre_matrix.npy"
)

OUTPUT_DIR = PROJECT_ROOT / "reports" / "model_architecture"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cinematch.models.wide_deep import WideDeepModel

class VisualizationWrapper(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(
        self,
        age_idx,
        gender_idx,
        occ_idx,
        fav_idx,
        candidate_idx,
    ):
        batch = {
            "age_idx": age_idx,
            "gender_idx": gender_idx,
            "occ_idx": occ_idx,
            "fav_idx": fav_idx,
            "candidate_idx": candidate_idx,
        }

        return self.model(batch)
def main():
    device = torch.device("cpu")

    # Load checkpoint
    checkpoint = torch.load(
        CHECKPOINT_PATH,
        map_location=device,
        weights_only=True,
    )

    # Load genre matrix
    genre_matrix = np.load(GENRE_MATRIX_PATH)

    model_config = checkpoint["model_config"]

    # Build model
    model = WideDeepModel(
        genre_matrix=torch.from_numpy(
            genre_matrix.astype(np.float32)
        ),
        n_age=7,
        n_gender=2,
        n_occupations=21,
        **model_config,
    )

    # Load trained weights
    model.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True,
    )

    model.to(device)
    model.eval()

    # --------------------------------------------------
    # Dummy input with valid dimensions and indices
    # --------------------------------------------------

    batch = {
        "age_idx": torch.tensor([2], dtype=torch.long),
        "gender_idx": torch.tensor([1], dtype=torch.long),
        "occ_idx": torch.tensor([4], dtype=torch.long),
        "fav_idx": torch.tensor(
            [[258, 260, 100, 0, 0, 0, 0, 0, 0, 0,
              0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
            dtype=torch.long,
        ),
        "candidate_idx": torch.tensor([500], dtype=torch.long),
    }

    # Verify a real forward pass first
    with torch.inference_mode():
        output = model(batch)

    print("Model loaded successfully")
    print("Output shape:", tuple(output.shape))
    print("Output:", output.tolist())

    # --------------------------------------------------
    # Generate graph
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    visual_model = VisualizationWrapper(model)

    graph = draw_graph(
        visual_model,
        input_data=(
            batch["age_idx"],
            batch["gender_idx"],
            batch["occ_idx"],
            batch["fav_idx"],
            batch["candidate_idx"],
        ),)

    graph.visual_graph.render(
        filename=str(OUTPUT_DIR / "cinematch_wide_deep"),
        format="png",
        cleanup=True,
    )

    print("\nGraph saved successfully:")
    print(OUTPUT_DIR / "cinematch_wide_deep.png")


if __name__ == "__main__":
    main()
