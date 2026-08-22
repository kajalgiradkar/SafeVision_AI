import os
import cv2
import torch 
from transformers import AutoProcessor, AutoModelForCausalLM
from PIL import Image
if __package__:
    from .models import ModelConfig
else:
    # Supports running this file directly from an IDE or Code Runner.
    from models import ModelConfig


class SceneCaption:

    def __init__(self):

        print("Loading Florence-2 Model...")

        auth_token = (
            os.environ.get("HUGGINGFACE_TOKEN")
            or os.environ.get("HF_AUTH_TOKEN")
            or os.environ.get("HF_TOKEN")
        )

        # BLIP is public. Explicitly opting out prevents a stale/invalid token
        # stored by the Hugging Face CLI from turning a public download into 401.
        kwargs = {"token": auth_token or False}

        def load_model(load_kwargs):
            self.processor = AutoProcessor.from_pretrained(
                 ModelConfig.FLORENCE_MODEL,
                 trust_remote_code=True,
                **load_kwargs,
          )
            self.model = AutoModelForCausalLM.from_pretrained(
                 ModelConfig.FLORENCE_MODEL,
                trust_remote_code=True,
                torch_dtype=torch.float16 if ModelConfig.DEVICE == "cuda" else torch.float32,
                **load_kwargs,
            ).to(ModelConfig.DEVICE)
        try:
            load_model(kwargs)
            print("Florence-2 Loaded Successfully!")
        except Exception as e:
            try:
                # When cached files exist, continue working even if a firewall
                # blocks Hugging Face's optional metadata request.
                load_model({**kwargs, "local_files_only": True})
                print("Florence-2 Loaded Successfully from local cache!")
            except Exception as inner_e:
               print(f"DEBUG - Actual error: {inner_e}")
               raise RuntimeError(
                   "Failed to load the Florence-2 model. Check that this computer can "
                   "reach https://huggingface.co (firewall, proxy, or internet connection)."
               ) from e
            
       #print(f"Florence-2 running on: {ModelConfig.DEVICE}")
       #print(f"Model dtype: {next(self.model.parameters()).dtype}")

    def describe(self, frame):
        return self.generate_caption(frame)

    def generate_caption(self, frame):

         rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
         image = Image.fromarray(rgb_frame)

         task_prompt = "<DETAILED_CAPTION>"

         inputs = self.processor(
            text=task_prompt,
            images=image,
            return_tensors="pt"
        ).to(ModelConfig.DEVICE, torch.float16 if ModelConfig.DEVICE == "cuda" else torch.float32)

         import time
         start_time = time.time()    
         output = self.model.generate(
             input_ids=inputs["input_ids"],
             pixel_values=inputs["pixel_values"],
             max_new_tokens=ModelConfig.MAX_NEW_TOKENS,
             num_beams=ModelConfig.NUM_BEAMS,
        )

         elapsed = time.time() - start_time
         print(f"DEBUG - Florence-2 caption generation took {elapsed:.2f} seconds.")

         generated_text = self.processor.batch_decode(
             output,
            skip_special_tokens=False
         )[0]

         parsed = self.processor.post_process_generation(
             generated_text,
             task=task_prompt,
             image_size=(image.width, image.height)
        )

         return parsed[task_prompt]


 