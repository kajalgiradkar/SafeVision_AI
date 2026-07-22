class CaptionFormatter:

    @staticmethod
    def format(caption):

        caption = caption.strip()

        if len(caption) == 0:

            return "Unable to understand the scene."

        caption = caption.capitalize()

        if not caption.endswith("."):

            caption += "."

        return caption