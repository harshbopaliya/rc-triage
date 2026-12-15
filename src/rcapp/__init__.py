"""Stagepass release candidate: a small ticket-booking web app used as a QA triage exercise."""

from .app import create_app
from .defects import ALL_DEFECTS, Defects

__all__ = ["ALL_DEFECTS", "Defects", "create_app"]
