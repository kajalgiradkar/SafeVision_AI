import os
import torch

# Configure multi-threaded CPU execution for fast inference
if not torch.cuda.is_available():
    threads = min(4, os.cpu_count() or 2)
    try:
        torch.set_num_threads(threads)
    except Exception:
        pass


class ModelConfig:

    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

    BLIP_MODEL = "Salesforce/blip-image-captioning-base"

    MAX_NEW_TOKENS = 15

    MIN_NEW_TOKENS = 0

    NUM_BEAMS = 1  # Fast greedy decoding (3x-5x faster on CPU than beam search)


