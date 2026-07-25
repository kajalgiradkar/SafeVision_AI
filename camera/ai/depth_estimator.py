import torch
import cv2

class DepthEstimator:

    def __init__(self):

        print("Loading MiDaS Model...")

        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        self.model_type = "MiDaS_small"

        self.midas = torch.hub.load(
            "intel-isl/MiDaS",
            self.model_type
        )

        self.midas.to(self.device)
        self.midas.eval()

        transforms = torch.hub.load(
            "intel-isl/MiDaS",
            "transforms"
        )

        self.transform = transforms.small_transform

        print("MiDaS Loaded Successfully!")

    def estimate_depth(self, frame):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        input_batch = self.transform(rgb).to(self.device)

        with torch.no_grad():

            prediction = self.midas(input_batch)

            prediction = torch.nn.functional.interpolate(
                prediction.unsqueeze(1),
                size=rgb.shape[:2],
                mode="bicubic",
                align_corners=False,
            ).squeeze()

        return prediction.cpu().numpy()