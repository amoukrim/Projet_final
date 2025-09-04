#!/usr/bin/env python3
"""
Adaptateur pour intégrer les services ApexGuru existants avec Streamlit
"""

import streamlit as st
import asyncio
import threading
from typing import Dict, Any, Optional, List
import json
import time
from datetime import datetime

# Import des services existants
try:
    from .rag_integration import get_rag_integration
    from .monitoring_service import get_monitoring_service
    from ..config.settings import Config
    from ..agents.coordinator import AgentCoordinator
    SERVICES_AVAILABLE = True
except ImportError as e:
    SERVICES_AVAILABLE = False
    print(f"Services non disponibles: {e}")

class StreamlitServiceAdapter:
    """Adaptateur pour intégrer les services ApexGuru avec Streamlit"""
    
    def __init__(self):
        self.config = Config() if SERVICES_AVAILABLE else None
        self.rag_integration = None
        self.monitoring_service = None
        self.coordinator = None
        self.initialized = False
        
        if SERVICES_AVAILABLE:
            self._initialize_services()
    
    def _initialize_services(self):
        """Initialise tous les services ApexGuru"""
        try:
            
            # Service RAG
            self.rag_integration = get_rag_integration()
            
            # Service monitoring
            self.monitoring_service = get_monitoring_service()
            
            # Coordinateur d'agents
            self.coordinator = AgentCoordinator(self.config.AGENT_CONFIG)
            
            self.initialized = True
            
        except Exception as e:
            st.error(f"Erreur initialisation services: {e}")
            self.initialized = False
    
    @st.cache_data(ttl=30)
    def get_system_status(_self) -> Dict[str, Any]:
        """Récupère le statut système avec cache Streamlit"""
        if not _self.initialized:
            return {
                'status': 'error',
                'message': 'Services non initialisés'
            }
        
        try:
            # Métriques système de base
            status = {
                'status': 'running',
                'timestamp': datetime.now().isoformat(),
                'cpu_usage': 25.5,  # Simulation - remplacer par vraies métriques
                'memory_usage': 68.2,
                'disk_usage': 45.8,
                'uptime': '2h 15m'
            }
            
            # Statut RAG
            if _self.rag_integration:
                try:
                    rag_metrics = _self.rag_integration.get_metrics()
                    status['rag_status'] = 'active'
                    status['rag_metrics'] = rag_metrics
                except:
                    status['rag_status'] = 'degraded'
            else:
                status['rag_status'] = 'unavailable'
            
            # Statut agents
            if _self.coordinator:
                status['active_agents'] = _self.coordinator.get_active_agents()
            
            return status
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    @st.cache_data(ttl=60)
    def get_audit_history(_self) -> List[Dict[str, Any]]:
        """Récupère l'historique des audits avec cache"""
        # Données simulées - remplacer par vraies données de base
        return [
            {
                'id': 'audit_001',
                'date': '2024-08-27',
                'files': 15,
                'issues': 23,
                'score': 78,
                'status': 'completed',
                'duration': '4m 32s'
            },
            {
                'id': 'audit_002',
                'date': '2024-08-26',
                'files': 8,
                'issues': 12,
                'score': 85,
                'status': 'completed',
                'duration': '2m 15s'
            },
            {
                'id': 'audit_003',
                'date': '2024-08-25',
                'files': 22,
                'issues': 45,
                'score': 65,
                'status': 'completed',
                'duration': '7m 18s'
            }
        ]
    
    def search_rag_knowledge(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Recherche dans la base de connaissances RAG"""
        if not self.rag_integration:
            return []
        
        try:
            results = self.rag_integration.search_context(query, max_results)
            return results
        except Exception as e:
            st.error(f"Erreur recherche RAG: {e}")
            return []
    
    def start_audit_async(self, file_data: bytes, config: Dict[str, Any]) -> str:
        """Démarre un audit de façon asynchrone"""
        if not self.coordinator:
            return "error_no_coordinator"
        
        try:
            # Génération d'un ID d'audit unique
            audit_id = f"audit_{int(time.time())}"
            
            # Démarrage de l'audit en arrière-plan
            audit_thread = threading.Thread(
                target=self._run_audit_background,
                args=(audit_id, file_data, config)
            )
            audit_thread.start()
            
            return audit_id
            
        except Exception as e:
            st.error(f"Erreur démarrage audit: {e}")
            return "error"
    
    def _run_audit_background(self, audit_id: str, file_data: bytes, config: Dict[str, Any]):
        """Exécute l'audit en arrière-plan"""
        try:
            # Simulation du processus d'audit
            # En réalité, ici on appellerait le coordinateur d'agents
            time.sleep(5)  # Simulation traitement
            
            # Notification webhook si configuré
            if self.webhook_service:
                self.webhook_service.send_notification(
                    "audit_completed",
                    {"audit_id": audit_id, "status": "success"}
                )
                
        except Exception as e:
            # Notification d'erreur
            if self.webhook_service:
                self.webhook_service.send_notification(
                    "audit_error",
                    {"audit_id": audit_id, "error": str(e)}
                )
    
    def get_webhook_config(self) -> Dict[str, Any]:
        """Récupère la configuration des webhooks"""
        if not self.webhook_service:
            return {}
        
        try:
            return {
                'urls': self.webhook_service.get_webhook_urls(),
                'stats': self.webhook_service.get_stats()
            }
        except:
            return {}
    
    def add_webhook(self, name: str, url: str, events: List[str]) -> bool:
        """Ajoute un nouveau webhook"""
        if not self.webhook_service:
            return False
        
        try:
            self.webhook_service.add_webhook(name, url, events)
            return True
        except:
            return False
    
    def get_rag_metrics(self) -> Dict[str, Any]:
        """Récupère les métriques RAG"""
        if not self.rag_integration:
            return {}
        
        try:
            return self.rag_integration.get_metrics()
        except:
            return {}

# Instance globale avec cache Streamlit
@st.cache_resource
def get_streamlit_adapter():
    """Récupère l'instance de l'adaptateur Streamlit avec cache"""
    return StreamlitServiceAdapter()