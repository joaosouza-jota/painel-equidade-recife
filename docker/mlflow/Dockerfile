# Servidor do MLflow com suporte a S3 (MinIO).
# A imagem oficial do MLflow não traz o boto3, que é o cliente de S3 que o servidor usa para gravar os
# artefatos (modelos, CSVs) no MinIO. Versões fixas para todo mundo ter o mesmo ambiente.
FROM ghcr.io/mlflow/mlflow:v3.18.0
RUN pip install --no-cache-dir boto3==1.44.18
