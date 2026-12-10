help:
	@echo "install       install dependencies"
	@echo "install-notebook       install dependencies"
	@echo "install-train       install dependencies"
	@echo "install-tracking       install dependencies"
	@echo "install-dev       install dependencies"
install:
	uv sync --all-groups
install-notebook:
	uv sync --group notebook
install-tracking:
	uv sync --group tracking
install-dev:
	uv sync --group dev
mlflow:
	mlflow ui \
  --backend-store-uri sqlite:////mnt/e/Mlops/cinematch/cinematch/mlflow.db \
  --host 0.0.0.0 \
  --port 5001