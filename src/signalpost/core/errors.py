class SignalPostError(Exception):
    """A problem to show to the user in plain words."""


class UnknownLayout(SignalPostError):
    """The file is readable, but its layout isn't one we know."""


class NeedAnswer(SignalPostError):
    """Loading can't continue until the user answers. Nothing has been changed."""
