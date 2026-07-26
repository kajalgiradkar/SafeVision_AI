import torch


class ModelConfig:

    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

    FLORENCE_MODEL = "microsoft/Florence-2-large"

    MAX_NEW_TOKENS = 30

    MIN_NEW_TOKENS = 0

    NUM_BEAMS = 3

