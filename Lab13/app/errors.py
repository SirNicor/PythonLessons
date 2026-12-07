class LabError(Exception):
    pass


class ValidationError(LabError):
    pass


class NotFoundError(LabError):
    pass


class StorageError(LabError):
    pass