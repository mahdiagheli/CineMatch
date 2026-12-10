
import numpy as np

from cinematch.data import load_processed
from cinematch.datasets import TrainPairDataset


def main():
    data = load_processed()

    dataset = TrainPairDataset(data, seed=42)

    labels = dataset.pair_label

    unique, counts = np.unique(labels, return_counts=True)

    print("=" * 45)
    print("Dataset Statistics")
    print("=" * 45)

    print(f"Total training pairs: {len(dataset)}")

    print("\nLabel Distribution:")
    for label, count in zip(unique, counts):
        name = "Positive" if label == 1 else "Negative"
        print(f"{name}: {count:,} ({count / len(labels):.2%})")

    print("\nClass Ratios:")
    print(f"Positive ratio: {(labels == 1).mean():.4f}")
    print(f"Negative ratio: {(labels == 0).mean():.4f}")

    print("\nSampling:")
    print(f"Random negative samples: {dataset.n_rand:,}")
    print(f"Random negative ratio: {dataset.n_rand / len(dataset):.4f}")


if __name__ == "__main__":
    main()
