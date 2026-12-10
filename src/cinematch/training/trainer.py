import random
import time
from pathlib import Path
from dataclasses import asdict
import mlflow
import numpy as np
import torch
import torch.nn as nn
from torch.nn.utils import clip_grad_norm_
from torch.utils.data import DataLoader
from cinematch.config import TOPK
from cinematch.datasets import TrainPairDataset
from cinematch.episodes import build_episodes
from cinematch.evaluation import evaluate
from cinematch.models.scoring import make_score_fn
from cinematch.models.wide_deep import WideDeepModel

from .config import ExperimentConfig


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class Trainer:
    def __init__(
        self,
        data,
        config: ExperimentConfig,
        device="cpu",
        checkpoint_path="artifacts/best_model.pt",
        experiment_name="CineMatch-WideDeep",
    ):
        self.data = data
        self.config = config
        self.device = torch.device(device)

        self.checkpoint_path = Path(checkpoint_path)
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

        self.experiment_name = experiment_name

        set_seed(config.training.seed)

        self.model = WideDeepModel(
            genre_matrix=data.G,
            embedding_dim=config.model.embedding_dim,
            demographic_embedding_dim=config.model.demographic_embedding_dim,
            hidden_dims=config.model.hidden_dims,
            dropout=config.model.dropout,
        ).to(self.device)

        self.optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=config.training.learning_rate,
            weight_decay=config.training.weight_decay,
        )

        self.criterion = nn.BCEWithLogitsLoss()

        self.train_dataset = TrainPairDataset(
            data,
            seed=config.training.seed,
            random_neg_ratio=config.training.random_neg_ratio,
        )

        self.train_loader = DataLoader(
            self.train_dataset,
            batch_size=config.training.batch_size,
            shuffle=True,
            num_workers=config.training.num_workers,
            pin_memory=False,
        )

        self.val_episodes = self._build_validation_episodes()

        self.best_score = float("-inf")
        self.best_epoch = 0
        self.best_state = None
        self.epochs_without_improvement = 0

    def _build_validation_episodes(self):
        """Create a fixed validation subset for consistent epoch comparisons."""

        train_cfg = self.config.training

        val_ids = np.asarray(self.data.split_ids["val"])

        rng = np.random.default_rng(train_cfg.eval_seed)

        n_users = min(train_cfg.val_max_users, len(val_ids))

        selected_ids = rng.choice(
            val_ids,
            size=n_users,
            replace=False,
        )

        episodes = build_episodes(
            self.data,
            selected_ids,
            k=train_cfg.eval_k,
            seed=train_cfg.eval_seed,
        )

        if not episodes:
            raise RuntimeError(
                "No validation episodes were created. "
                "Check eval_k, MIN_HOLDOUT and validation users."
            )

        print(f"Validation episodes: {len(episodes)}")

        return episodes

    def _train_one_epoch(self, epoch):
        self.model.train()

        self.train_dataset.set_epoch(epoch)

        total_loss = 0.0
        total_samples = 0

        for batch in self.train_loader:
            labels = batch["label"].to(
                self.device,
                dtype=torch.float32,
            )

            model_inputs = {
                key: batch[key].to(self.device)
                for key in (
                    "age_idx",
                    "gender_idx",
                    "occ_idx",
                    "fav_idx",
                    "candidate_idx",
                )
            }

            self.optimizer.zero_grad(set_to_none=True)

            logits = self.model(model_inputs)

            loss = self.criterion(logits, labels)

            loss.backward()

            clip_grad_norm_(
                self.model.parameters(),
                max_norm=self.config.training.grad_clip_norm,
            )

            self.optimizer.step()

            batch_size = labels.size(0)

            total_loss += loss.item() * batch_size
            total_samples += batch_size

        if total_samples == 0:
            raise RuntimeError("Training dataset is empty.")

        return total_loss / total_samples

    def _validate(self):
        self.model.eval()

        score_fn = make_score_fn(
            self.model,
            device=self.device,
            batch_size=512,
        )

        metrics = evaluate(
            self.data,
            self.val_episodes,
            score_fn,
            topk=TOPK,
            seed=self.config.training.eval_seed,
        )

        return metrics.to_dict()

    def _save_checkpoint(self, epoch, val_metrics):
        """Save the best checkpoint locally, not in MLflow."""

        model_state = {
            key: value.detach().cpu().clone()
            for key, value in self.model.state_dict().items()
        }

        checkpoint = {
            "epoch": epoch,
            "best_val_ndcg": val_metrics["ndcg"],
            "model_state_dict": model_state,
            "model_config": asdict(self.config.model),
            "training_config": asdict(self.config.training),
        }

        temp_path = self.checkpoint_path.with_name(
            self.checkpoint_path.name + ".tmp"
        )

        torch.save(checkpoint, temp_path)
        temp_path.replace(self.checkpoint_path)

        self.best_state = model_state

    def _log_parameters(self):
        params = {}

        for key, value in asdict(self.config.model).items():
            params[f"model.{key}"] = str(value)

        for key, value in asdict(self.config.training).items():
            params[f"training.{key}"] = str(value)

        params["device"] = str(self.device)
        params["train_samples"] = len(self.train_dataset)
        params["validation_episodes"] = len(self.val_episodes)

        mlflow.log_params(params)

    def fit(self):
        if len(self.train_dataset) == 0:
            raise RuntimeError("Training dataset is empty.")

        if not self.train_dataset.n_pairs:
            raise RuntimeError("No observed training pairs were created.")

        mlflow.set_experiment(self.experiment_name)

        with mlflow.start_run(run_name="wide-deep-training"):

            self._log_parameters()

            print("\nStarting training...")
            print(f"Device: {self.device}")
            print(f"Training samples: {len(self.train_dataset):,}")
            print(f"Epochs: {self.config.training.epochs}")
            print("-" * 60)

            for epoch in range(1, self.config.training.epochs + 1):

                start_time = time.perf_counter()

                train_loss = self._train_one_epoch(epoch)
                val_metrics = self._validate()

                epoch_time = time.perf_counter() - start_time

                val_ndcg = float(val_metrics["ndcg"])

                improved = (
                    val_ndcg
                    > self.best_score + self.config.training.min_delta
                )

                if improved:
                    self.best_score = val_ndcg
                    self.best_epoch = epoch
                    self.epochs_without_improvement = 0

                    self._save_checkpoint(epoch, val_metrics)
                else:
                    self.epochs_without_improvement += 1

                # Log metrics to MLflow
                mlflow.log_metric(
                    "train_loss",
                    train_loss,
                    step=epoch,
                )

                mlflow.log_metric(
                    "epoch_seconds",
                    epoch_time,
                    step=epoch,
                )

                for name, value in val_metrics.items():
                    mlflow.log_metric(
                        f"val_{name}_at_{TOPK}",
                        float(value),
                        step=epoch,
                    )

                mlflow.log_metric(
                    "best_val_ndcg",
                    self.best_score,
                    step=epoch,
                )

                status = "BEST" if improved else ""

                print(
                    f"Epoch {epoch:02d}/{self.config.training.epochs} | "
                    f"Train Loss: {train_loss:.5f} | "
                    f"Val NDCG@{TOPK}: {val_ndcg:.5f} | "
                    f"Val Recall@{TOPK}: {val_metrics['recall']:.5f} | "
                    f"Time: {epoch_time:.1f}s | "
                    f"{status}"
                )

                if (
                    self.epochs_without_improvement
                    >= self.config.training.early_stopping_patience
                ):
                    print("\nEarly stopping triggered.")
                    break

            if self.best_state is None:
                raise RuntimeError("No best checkpoint was saved.")

            # Restore the best model in memory
            self.model.load_state_dict(self.best_state)

            mlflow.log_param("best_epoch", self.best_epoch)
            mlflow.log_metric("final_best_val_ndcg", self.best_score)

            print("\n" + "=" * 60)
            print("Training completed.")
            print(f"Best epoch: {self.best_epoch}")
            print(f"Best Validation NDCG@{TOPK}: {self.best_score:.5f}")
            print(f"Checkpoint: {self.checkpoint_path}")
            print("=" * 60)

        return self.model
