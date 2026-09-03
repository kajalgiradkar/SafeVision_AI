import torch
import cv2

import numpy as np

class DepthEstimator:

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model_type = "MiDaS_small"
        self.midas = None
        self.transform = None

        try:
            print("Loading MiDaS Model...")
            self.midas = torch.hub.load(
                "intel-isl/MiDaS",
                self.model_type,
                trust_repo=True,
                verbose=False
            )
            self.midas.to(self.device)
            self.midas.eval()

            transforms = torch.hub.load(
                "intel-isl/MiDaS",
                "transforms",
                trust_repo=True,
                verbose=False
            )
            self.transform = transforms.small_transform
            print("MiDaS Loaded Successfully!")
        except Exception as exc:
            print(f"[DepthEstimator] Warning: Could not load MiDaS from PyTorch Hub: {exc}. Using geometric depth fallback.")
            self.midas = None
            self.transform = None

    def estimate_depth(self, frame):
        h, w = frame.shape[:2]
        if self.midas is not None and self.transform is not None:
            try:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                input_batch = self.transform(rgb).to(self.device)

                with torch.no_grad():
                    prediction = self.midas(input_batch)
                    prediction = torch.nn.functional.interpolate(
                        prediction.unsqueeze(1),
                        size=(h, w),
                        mode="bicubic",
                        align_corners=False,
                    ).squeeze()

                raw_depth = prediction.cpu().numpy()
                d_min, d_max = float(np.min(raw_depth)), float(np.max(raw_depth))
                if d_max > d_min:
                    normalized_depth = (raw_depth - d_min) / (d_max - d_min)
                else:
                    normalized_depth = np.full((h, w), 0.5, dtype=np.float32)
                return normalized_depth
            except Exception as e:
                print(f"[DepthEstimator] Runtime inference error: {e}. Using geometric depth.")

        # Resilient geometric perspective fallback:
        # Objects lower in the image plane (closer to the camera/ground) are closer; higher are farther.
        y_coords = np.linspace(0.2, 0.85, h, dtype=np.float32)[:, None]
        fallback_depth = np.repeat(y_coords, w, axis=1)
        return fallback_depth