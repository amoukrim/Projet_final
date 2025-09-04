"""
Métriques RAG spécialisées pour ApexGuru
Extension des métriques de base avec des données spécifiques à l'audit Apex
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from collections import defaultdict, Counter

@dataclass
class ApexRAGMetrics:
    """Métriques spécialisées pour l'audit Apex avec RAG"""
    
    # Métriques d'analyse de code
    code_analyses_enhanced: int = 0
    context_generations_total: int = 0
    avg_context_generation_time: float = 0.0
    
    # Métriques par type d'issue Apex
    soql_injection_contexts: int = 0
    sharing_violation_contexts: int = 0
    performance_issue_contexts: int = 0
    test_coverage_contexts: int = 0
    
    # Métriques de recommandations
    recommendations_generated: int = 0
    recommendations_by_severity: Dict[str, int] = field(default_factory=lambda: {'high': 0, 'medium': 0, 'low': 0})
    recommendations_by_category: Dict[str, int] = field(default_factory=dict)
    
    # Efficacité des recommandations
    recommendations_applied: int = 0
    recommendations_ignored: int = 0
    avg_recommendations_per_issue: float = 0.0
    
    # Métriques de qualité
    high_confidence_matches: int = 0
    successful_context_generations: int = 0
    failed_context_generations: int = 0
    
    # Patterns Apex détectés
    apex_patterns_identified: Dict[str, int] = field(default_factory=dict)
    apex_best_practices_suggested: int = 0
    
    # Métriques temporelles
    peak_usage_hours: List[int] = field(default_factory=list)
    context_generation_history: List[Dict[str, Any]] = field(default_factory=list)


class ApexRAGMetricsCollector:
    """Collecteur de métriques spécialisées pour ApexGuru"""
    
    def __init__(self):
        self.logger = logging.getLogger("ApexRAGMetricsCollector")
        self.metrics = ApexRAGMetrics()
        
        # Historique pour calculs temporels
        self.context_generation_times = []
        self.recommendation_history = []
        self.pattern_detection_history = []
        
        # Cache pour optimisation
        self.daily_stats_cache = {}
        self.last_cache_update = None
    
    def record_code_analysis_enhanced(self, file_path: str, analysis_time: float, context_generated: bool):
        """Enregistre une analyse de code enrichie par RAG"""
        
        self.metrics.code_analyses_enhanced += 1
        
        if context_generated:
            self.metrics.context_generations_total += 1
            self.metrics.successful_context_generations += 1
            
            # Mise à jour du temps moyen
            self.context_generation_times.append(analysis_time)
            if len(self.context_generation_times) > 1000:  # Garde seulement les 1000 derniers
                self.context_generation_times.pop(0)
            
            self.metrics.avg_context_generation_time = sum(self.context_generation_times) / len(self.context_generation_times)
            
            # Historique détaillé
            self.metrics.context_generation_history.append({
                'timestamp': datetime.now().isoformat(),
                'file_path': file_path,
                'generation_time': analysis_time,
                'hour': datetime.now().hour
            })
        else:
            self.metrics.failed_context_generations += 1
        
        # Mise à jour des heures de pic
        current_hour = datetime.now().hour
        self.metrics.peak_usage_hours.append(current_hour)
        if len(self.metrics.peak_usage_hours) > 100:  # Garde seulement les 100 derniers
            self.metrics.peak_usage_hours.pop(0)
    
    def record_issue_context_generation(self, issue_type: str, confidence: str, context_length: int):
        """Enregistre la génération de contexte pour un type d'issue spécifique"""
        
        # Comptage par type d'issue
        if issue_type == 'soql_injection':
            self.metrics.soql_injection_contexts += 1
        elif issue_type == 'sharing_violation':
            self.metrics.sharing_violation_contexts += 1
        elif issue_type == 'performance_issue':
            self.metrics.performance_issue_contexts += 1
        elif issue_type == 'test_coverage':
            self.metrics.test_coverage_contexts += 1
        
        # Comptage par niveau de confiance
        if confidence == 'high':
            self.metrics.high_confidence_matches += 1
    
    def record_recommendations_generated(self, issue_type: str, severity: str, recommendations: List[str], applied_count: int = 0):
        """Enregistre les recommandations générées"""
        
        recommendation_count = len(recommendations)
        self.metrics.recommendations_generated += recommendation_count
        
        # Par sévérité
        if severity in self.metrics.recommendations_by_severity:
            self.metrics.recommendations_by_severity[severity] += recommendation_count
        
        # Par catégorie
        if issue_type not in self.metrics.recommendations_by_category:
            self.metrics.recommendations_by_category[issue_type] = 0
        self.metrics.recommendations_by_category[issue_type] += recommendation_count
        
        # Efficacité
        self.metrics.recommendations_applied += applied_count
        self.metrics.recommendations_ignored += (recommendation_count - applied_count)
        
        # Moyenne par issue
        total_issues = sum(self.metrics.recommendations_by_category.values())
        if total_issues > 0:
            self.metrics.avg_recommendations_per_issue = self.metrics.recommendations_generated / total_issues
        
        # Historique
        self.recommendation_history.append({
            'timestamp': datetime.now().isoformat(),
            'issue_type': issue_type,
            'severity': severity,
            'count': recommendation_count,
            'applied': applied_count
        })
    
    def record_apex_pattern_detected(self, pattern_type: str, file_path: str, confidence: float):
        """Enregistre la détection d'un pattern Apex"""
        
        if pattern_type not in self.metrics.apex_patterns_identified:
            self.metrics.apex_patterns_identified[pattern_type] = 0
        self.metrics.apex_patterns_identified[pattern_type] += 1
        
        # Si c'est un pattern de bonne pratique suggérée
        if pattern_type in ['best_practice', 'security_pattern', 'performance_pattern']:
            self.metrics.apex_best_practices_suggested += 1
        
        # Historique
        self.pattern_detection_history.append({
            'timestamp': datetime.now().isoformat(),
            'pattern_type': pattern_type,
            'file_path': file_path,
            'confidence': confidence
        })
    
    def get_apex_specific_metrics(self) -> Dict[str, Any]:
        """Retourne les métriques spécifiques à ApexGuru"""
        
        # Calcul des métriques dérivées
        total_contexts = self.metrics.context_generations_total
        success_rate = (self.metrics.successful_context_generations / total_contexts * 100) if total_contexts > 0 else 0
        
        recommendation_efficiency = (self.metrics.recommendations_applied / self.metrics.recommendations_generated * 100) if self.metrics.recommendations_generated > 0 else 0
        
        # Analyse des heures de pic
        peak_hours_analysis = Counter(self.metrics.peak_usage_hours)
        top_peak_hours = peak_hours_analysis.most_common(3)
        
        # Patterns les plus détectés
        top_patterns = sorted(self.metrics.apex_patterns_identified.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            'code_analysis_metrics': {
                'total_analyses_enhanced': self.metrics.code_analyses_enhanced,
                'total_context_generations': self.metrics.context_generations_total,
                'context_generation_success_rate': round(success_rate, 2),
                'avg_context_generation_time_ms': round(self.metrics.avg_context_generation_time * 1000, 2),
                'failed_generations': self.metrics.failed_context_generations
            },
            'issue_type_distribution': {
                'soql_injection_contexts': self.metrics.soql_injection_contexts,
                'sharing_violation_contexts': self.metrics.sharing_violation_contexts,
                'performance_issue_contexts': self.metrics.performance_issue_contexts,
                'test_coverage_contexts': self.metrics.test_coverage_contexts
            },
            'recommendation_metrics': {
                'total_recommendations': self.metrics.recommendations_generated,
                'recommendations_by_severity': dict(self.metrics.recommendations_by_severity),
                'recommendations_by_category': dict(self.metrics.recommendations_by_category),
                'recommendation_efficiency_percent': round(recommendation_efficiency, 2),
                'avg_recommendations_per_issue': round(self.metrics.avg_recommendations_per_issue, 2),
                'applied_vs_ignored': {
                    'applied': self.metrics.recommendations_applied,
                    'ignored': self.metrics.recommendations_ignored
                }
            },
            'apex_patterns': {
                'total_patterns_detected': sum(self.metrics.apex_patterns_identified.values()),
                'best_practices_suggested': self.metrics.apex_best_practices_suggested,
                'top_detected_patterns': top_patterns,
                'high_confidence_matches': self.metrics.high_confidence_matches
            },
            'usage_analytics': {
                'peak_usage_hours': [{'hour': hour, 'usage_count': count} for hour, count in top_peak_hours],
                'total_peak_recordings': len(self.metrics.peak_usage_hours)
            }
        }
    
    def get_quality_metrics(self) -> Dict[str, Any]:
        """Métriques de qualité du système RAG pour Apex"""
        
        # Calculs de qualité
        total_recommendations = self.metrics.recommendations_generated
        high_severity_recommendations = self.metrics.recommendations_by_severity.get('high', 0)
        
        quality_score = 0
        if total_recommendations > 0:
            # Score basé sur le taux de recommandations high severity appliquées
            high_severity_ratio = high_severity_recommendations / total_recommendations
            application_rate = self.metrics.recommendations_applied / total_recommendations
            quality_score = (high_severity_ratio * 0.6 + application_rate * 0.4) * 100
        
        return {
            'overall_quality_score': round(quality_score, 2),
            'recommendation_precision': {
                'high_severity_ratio': round((high_severity_recommendations / total_recommendations * 100) if total_recommendations > 0 else 0, 2),
                'application_rate': round((self.metrics.recommendations_applied / total_recommendations * 100) if total_recommendations > 0 else 0, 2)
            },
            'context_generation_reliability': {
                'success_rate': round((self.metrics.successful_context_generations / self.metrics.context_generations_total * 100) if self.metrics.context_generations_total > 0 else 0, 2),
                'avg_generation_time': round(self.metrics.avg_context_generation_time * 1000, 2)
            },
            'pattern_detection_effectiveness': {
                'patterns_per_analysis': round(sum(self.metrics.apex_patterns_identified.values()) / max(1, self.metrics.code_analyses_enhanced), 2),
                'best_practices_coverage': round((self.metrics.apex_best_practices_suggested / max(1, self.metrics.code_analyses_enhanced) * 100), 2)
            }
        }
    
    def get_business_impact_metrics(self) -> Dict[str, Any]:
        """Métriques d'impact métier du RAG"""
        
        # Calcul de l'impact sur la qualité du code
        total_issues_addressed = sum([
            self.metrics.soql_injection_contexts,
            self.metrics.sharing_violation_contexts,
            self.metrics.performance_issue_contexts,
            self.metrics.test_coverage_contexts
        ])
        
        # Estimation des problèmes évités grâce aux recommandations
        critical_issues_prevented = self.metrics.recommendations_by_severity.get('high', 0)
        
        return {
            'code_quality_impact': {
                'total_issues_addressed': total_issues_addressed,
                'critical_issues_prevented': critical_issues_prevented,
                'recommendations_applied': self.metrics.recommendations_applied,
                'best_practices_promoted': self.metrics.apex_best_practices_suggested
            },
            'productivity_metrics': {
                'avg_context_generation_time_ms': round(self.metrics.avg_context_generation_time * 1000, 2),
                'recommendations_per_analysis': round(self.metrics.avg_recommendations_per_issue, 2),
                'automated_guidance_provided': self.metrics.recommendations_generated
            },
            'learning_and_improvement': {
                'pattern_recognition_growth': len(self.metrics.apex_patterns_identified),
                'knowledge_base_effectiveness': round((self.metrics.high_confidence_matches / max(1, self.metrics.context_generations_total) * 100), 2)
            }
        }
    
    def reset_metrics(self):
        """Remet à zéro les métriques (utile pour les tests ou reset périodique)"""
        self.metrics = ApexRAGMetrics()
        self.context_generation_times.clear()
        self.recommendation_history.clear()
        self.pattern_detection_history.clear()
        self.daily_stats_cache.clear()
        self.logger.info("Métriques ApexRAG réinitialisées")


# Instance globale du collecteur de métriques
_apex_metrics_collector = None

def get_apex_metrics_collector() -> ApexRAGMetricsCollector:
    """Récupère l'instance globale du collecteur de métriques Apex"""
    global _apex_metrics_collector
    if _apex_metrics_collector is None:
        _apex_metrics_collector = ApexRAGMetricsCollector()
    return _apex_metrics_collector