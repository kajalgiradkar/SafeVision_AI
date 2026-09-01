import os
import cv2
from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
if __package__:
    from .models import ModelConfig
else:
    # Supports running this file directly from an IDE or Code Runner.
    from models import ModelConfig


class SceneCaption:

    def __init__(self):

        print("Loading BLIP Model...")

        auth_token = (
            os.environ.get("HUGGINGFACE_TOKEN")
            or os.environ.get("HF_AUTH_TOKEN")
            or os.environ.get("HF_TOKEN")
        )

        # BLIP is public. Explicitly opting out prevents a stale/invalid token
        # stored by the Hugging Face CLI from turning a public download into 401.
        kwargs = {"token": auth_token or False}

        def load_model(load_kwargs):
            self.processor = BlipProcessor.from_pretrained(
                ModelConfig.BLIP_MODEL,
                **load_kwargs,
            )
            self.model = BlipForConditionalGeneration.from_pretrained(
                ModelConfig.BLIP_MODEL,
                **load_kwargs,
            ).to(ModelConfig.DEVICE)

        try:
            load_model(kwargs)
            print("BLIP Loaded Successfully!")
        except Exception as e:
            try:
                # When cached files exist, continue working even if a firewall
                # blocks Hugging Face's optional metadata request.
                load_model({**kwargs, "local_files_only": True})
                print("BLIP Loaded Successfully from local cache!")
            except Exception:
                raise RuntimeError(
                    "Failed to load the public BLIP model. Check that this computer can "
                    "reach https://huggingface.co (firewall, proxy, or internet connection). "
                    "A Hugging Face token is normally not required for this model."
                ) from e

    def describe(self, frame):
        return self.generate_caption(frame)

    def generate_caption(self, frame):
        if frame is None or frame.size == 0:
            return "Unable to capture image."

        # 1. Resize large frames for fast Vision-Transformer encoding (max 384px)
        h, w = frame.shape[:2]
        max_dim = 384
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            new_w, new_h = int(w * scale), int(h * scale)
            proc_frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        else:
            proc_frame = frame

        rgb_frame = cv2.cvtColor(proc_frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)

        import torch
        with torch.inference_mode():
            inputs = self.processor(
                images=image,
                return_tensors="pt"
            ).to(ModelConfig.DEVICE)

            output = self.model.generate(
                **inputs,
                max_new_tokens=ModelConfig.MAX_NEW_TOKENS,
                min_new_tokens=ModelConfig.MIN_NEW_TOKENS,
                num_beams=ModelConfig.NUM_BEAMS,
                do_sample=False,
            )

            caption = self.processor.decode(
                output[0],
                skip_special_tokens=True
            )

        return caption

