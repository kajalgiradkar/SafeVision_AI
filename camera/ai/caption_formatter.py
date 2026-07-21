class CaptionFormatter:

    @staticmethod
    def improve(caption):

        import re

        caption = caption.strip()
        if not caption:
            return caption

        caption = caption.rstrip(".")
        caption = re.sub(r"\s+", " ", caption)

        if not re.match(r"^(A|An|The|There is|There are|This is|These are) ", caption, re.I):
            caption = "A " + caption

        caption = re.sub(
            r"^(A|An|The) ([^ ]+) ([a-z]+ing)(.*)$",
            lambda m: f"{m.group(1)} {m.group(2)} is {m.group(3)}{m.group(4)}",
            caption,
            flags=re.I,
        )

        caption_lower = caption.lower()
        known_starts = r"^(a|an|the|there is|there are|this is|these are|a scene with|an image of|the image shows|a photo of|photo of)\b"
        if not re.match(known_starts, caption_lower, re.I):
            caption = "a " + caption
            caption_lower = caption.lower()

        gerund_match = re.match(r"^(a|an|the)\s+(\w+)\s+([a-z]+ing\b.*)$", caption_lower)
        if gerund_match:
            article, noun, rest = gerund_match.groups()
            aux = "are" if noun.endswith("s") or noun in {"people", "children", "men", "women", "dogs", "cars"} else "is"
            caption = f"{article} {noun} {aux} {rest}"

        caption = caption.capitalize()
        if not caption.endswith("."):
            caption += "."

        return caption