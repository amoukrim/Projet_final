#!/usr/bin/env python3
"""
Module agents pour ApexGuru
Architecture multi-agents pour l'audit et la correction de code Apex
"""

from .audit_agent import AuditAgent
from .correction_agent import CorrectionAgent
from .coordinator import AgentCoordinator

__all__ = [
    'AuditAgent',
    'CorrectionAgent', 
    'AgentCoordinator'
]

__version__ = "1.0.0"
__description__ = "Système multi-agents pour l'audit et la correction de code Apex"