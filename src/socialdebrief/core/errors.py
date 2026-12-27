class SocialDebriefError(Exception):
    """A problem to show to the user in plain words."""


class UnknownLayout(SocialDebriefError):
    """The file is readable, but its layout isn't one we know."""


class NeedAnswer(SocialDebriefError):
    """Loading can't continue until the user answers. Nothing has been changed."""


class NotRecognised(SocialDebriefError):
    """Not a file we know. Beside a real export in the same folder, it is left out."""


class AskColumns(NotRecognised, NeedAnswer):
    """Not a file we know, but the user can say what its columns are."""
