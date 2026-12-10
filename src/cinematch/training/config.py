
from dataclasses import dataclass


@dataclass
class ModelConfig:
    embedding_dim: int = 32
    demographic_embedding_dim: int = 8
    hidden_dims: tuple[int, ...] = (256, 128)
    dropout: float = 0.2


@dataclass
class TrainingConfig:
    seed: int = 42
    batch_size: int = 128
    epochs: int = 50

    learning_rate: float = 1e-3
    weight_decay: float = 1e-4

    random_neg_ratio: float = 1.0

    early_stopping_patience: int = 5
    min_delta: float = 1e-4

    num_workers: int = 0
    grad_clip_norm: float = 5.0

    eval_k: int = 10
    eval_seed: int = 42
    val_max_users: int = 200


@dataclass
class ExperimentConfig:
    model: ModelConfig
    training: TrainingConfig
