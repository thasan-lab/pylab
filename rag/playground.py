"""Scratch file for trying things out.

This demonstrates building a "pipe" in Python using operator overloading.
Python has no built-in pipe operator like F#'s `|>` or the shell's `|`, but we
can borrow the bitwise-OR operator `|` and give it a new meaning for our own
objects by defining the `__or__` method. That lets us write:

    double | increment | square

and have it mean "run double, then feed the result into increment, then into
square" — a left-to-right pipeline.
"""


class Pipe:
    """Wraps a function so it can be chained with the | operator."""

    def __init__(self, func):
        # Store the underlying function (e.g. the `double` function) so we can
        # call it later and combine it with other Pipes.
        self.func = func

    def __or__(self, other: "Pipe") -> "Pipe":
        # Python calls this method when it sees `self | other`.
        # We build a small function that runs this Pipe first, then the next
        # one, and wrap it in a brand-new Pipe.
        #   double | increment  ->  a Pipe that does increment(double(n))
        def combined(n):
            first_result = self.func(n)       # run this Pipe (e.g. double)
            return other.func(first_result)   # feed it into the next (e.g. increment)

        return Pipe(combined)

    def __call__(self, n: float) -> float:
        # Python calls this when we use the Pipe like a function: `pipeline(3)`.
        # It simply runs the (possibly composed) function on the input.
        return self.func(n)


def pipe(func):
    """Decorator that turns a plain function into a Pipe so it works with |."""
    return Pipe(func)


class MathPipe:
    """Three math functions on one number, combined with a pipe."""

    # Each function is written normally with `def`. The @pipe decorator wraps
    # the function in a Pipe, so it can take part in `double | increment | ...`.
    @pipe
    def double(n):
        return n * 2

    @pipe
    def increment(n):
        return n + 1

    @pipe
    def square(n):
        return n ** 2


if __name__ == "__main__":
    # Compose the three functions into a single pipeline using `|`.
    pipeline = MathPipe.double | MathPipe.increment | MathPipe.square

    # Run the pipeline on the number 3. The value flows through each step:
    #   3 -> double -> 6 -> increment -> 7 -> square -> 49
    result = pipeline(3)
    print(result)
