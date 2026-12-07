class UniversityError(Exception):
    pass


class StudentNotFoundError(UniversityError):
    pass


class ValidationError(UniversityError):
    pass


class ProtocolError(Exception):
    pass