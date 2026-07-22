import time


class MemoryEngine:

    def __init__(self):

        self.memory = {}

        self.cooldown = 5

    def should_speak(self, obj):

        current = time.time()

        if obj not in self.memory:

            self.memory[obj] = current

            return True

        elapsed = current - self.memory[obj]

        if elapsed >= self.cooldown:

            self.memory[obj] = current

            return True

        return False

    def touch(self, obj):
        """Update the memory timestamp for `obj` to now."""
        self.memory[obj] = time.time()