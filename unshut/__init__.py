"""Unshut: search a whole library by meaning, offline, from one file. Local first, your own key for the rest.
https://unshut.org"""
from .library import Library
from .router import Router
__version__ = '0.2.3'
__all__ = ['Library', 'Router']
