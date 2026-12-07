# tests/test_repository.py
from dataclasses import replace
from decimal import Decimal

import pytest

from errors import ConflictError, NotFoundError
from models.entities import Session
from repositories.file_repository import FileRepository
from repositories.serialization import (
    session_from_dict, session_to_dict, ticket_from_dict, ticket_to_dict,
)


def test_crud(repos, session):
    sessions, _ = repos
    sessions.add(session)
    assert sessions.get(session.id) == session
    assert sessions.get_all() == [session]
    updated = replace(session, movie="Дюна 2")
    sessions.update(updated)
    assert sessions.get(session.id).movie == "Дюна 2"
    sessions.delete(session.id)
    assert sessions.get(session.id) is None
    assert sessions.get_all() == []


def test_duplicate_and_missing(repos, session):
    sessions, _ = repos
    sessions.add(session)
    with pytest.raises(ConflictError):
        sessions.add(session)
    with pytest.raises(NotFoundError):
        sessions.delete("nope")
    with pytest.raises(NotFoundError):
        sessions.update(Session("nope", "Фильм", "A", session.start, Decimal("100")))


def test_repository_returns_copies(repos, session):
    sessions, _ = repos
    sessions.add(session)
    sessions.update(session.with_seat_taken(1, 1))
    assert sessions.get(session.id).occupied == frozenset({"1:1"})
    assert session.occupied == frozenset()


def test_file_persistence(tmp_path, session, factory):
    path_s, path_t = tmp_path / "s.json", tmp_path / "t.json"
    s_repo = FileRepository(path_s, session_to_dict, session_from_dict)
    t_repo = FileRepository(path_t, ticket_to_dict, ticket_from_dict)
    s_repo.add(session.with_seat_taken(2, 2))
    student = factory.create("student", session_id=session.id, row=2, seat=2,
                             price=Decimal("280"), customer="Сидоров", student_card="СТ-7")
    vip = factory.create("vip", session_id=session.id, row=3, seat=3,
                         price=Decimal("640"), customer="Петров")
    t_repo.add(student)
    t_repo.add(vip)

    reopened_t = FileRepository(path_t, ticket_to_dict, ticket_from_dict)
    reopened_s = FileRepository(path_s, session_to_dict, session_from_dict)
    assert reopened_t.get(student.id) == student
    assert reopened_t.get(vip.id) == vip
    assert reopened_s.get(session.id).occupied == frozenset({"2:2"})