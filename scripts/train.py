
from pathlib import Path
import mlflow
from cinematch.data import load_processed
from cinematch.training.config import (
    ExperimentConfig,
    ModelConfig,
    TrainingConfig,
)
from cinematch.training.trainer import Trainer
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
CHECKPOINT_PATH = PROJECT_ROOT / "artifacts" / "best_model.pt"
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"

EXPERIMENT_NAME = "CineMatch-WideDeep"


def main():
    tracking_uri = f"sqlite:///{MLFLOW_DB}"
    mlflow.set_tracking_uri(tracking_uri)

    print("=" * 60)
    print("CineMatch - Wide & Deep Training")
    print("=" * 60)

    print("\nLoading processed data...")
    data = load_processed(d=str(DATA_DIR))

    print("Data loaded successfully.")
    config = ExperimentConfig(
    model=ModelConfig(),
    training=TrainingConfig(),)
    trainer = Trainer(
        data=data,
        config=config,
        device="cpu",
        checkpoint_path=CHECKPOINT_PATH,
        experiment_name=EXPERIMENT_NAME,
    )
    trainer.fit()


if __name__ == "__main__":
    main()
