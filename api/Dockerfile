FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
# CPU wheel: this container has no NVIDIA GPU, and the default torch
# package pulls the full CUDA stack.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt \
 && python -c "import torch, sentence_transformers; assert '+cpu' in torch.__version__, torch.__version__"

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
