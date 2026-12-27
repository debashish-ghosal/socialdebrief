class DidThatLandError(Exception):
    """A problem to show to the user in plain words."""


class UnknownLayout(DidThatLandError):
    """The file is readable, but its layout isn't one we know."""


class NeedAnswer(DidThatLandError):
    """Loading can't continue until the user answers. Nothing has been changed."""
