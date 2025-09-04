"""
Évaluateur de métriques pour ApexGuru
Évalue la qualité des analyses RAG, audits et performances système
"""

import logging
import time
import statistics
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import re

@dataclass
class MetricResult:
    """Résultat d'une évaluation métrique"""
    name: str
    value: float
    threshold: float
    status: str  # 'excellent', 'good', 'acceptable', 'poor'
    details: Dict[str, Any]
    timestamp: datetime

class MetricsEvaluator:
    """Évaluateur de métriques de qualité pour ApexGuru"""
    
    def __init__(self):
        self.logger = logging.getLogger("MetricsEvaluator")
        
        # Seuils de qualité par défaut
        self.quality_thresholds = {
            'audit_completeness': {'excellent': 0.95, 'good': 0.85, 'acceptable': 0.70},
            'correction_accuracy': {'excellent': 0.90, 'good': 0.75, 'acceptable': 0.60},
            'rag_relevance': {'excellent': 0.85, 'good': 0.70, 'acceptable': 0.55},
            'response_time': {'excellent': 10.0, 'good': 30.0, 'acceptable': 60.0},  # secondes
            'memory_efficiency': {'excellent': 0.70, 'good': 0.85, 'acceptable': 0.95},  # % utilisé
            'bleu_score': {'excellent': 0.6, 'good': 0.4, 'acceptable': 0.2},
            'rouge_score': {'excellent': 0.5, 'good': 0.3, 'acceptable': 0.15}
        }
        
        # Historique des métriques
        self.metrics_history: List[MetricResult] = []
        
        # Patterns pour évaluation textuelle
        self.text_patterns = {
            'code_keywords': [
                'class', 'method', 'variable', 'function', 'apex', 'salesforce',
                'soql', 'dml', 'trigger', 'batch', 'schedule'
            ],
            'security_keywords': [
                'security', 'permission', 'sharing', 'injection', 'validation',
                'encrypt', 'authenticate', 'authorize'
            ],
            'quality_keywords': [
                'refactor', 'optimize', 'improve', 'best practice', 'maintainable',
                'readable', 'performance', 'efficiency'
            ]
        }
    
    def evaluate_audit_metrics(self, audit_results: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue les métriques d'audit de code"""
        
        metrics = {}
        
        try:
            # Complétude de l'audit
            completeness = self._calculate_audit_completeness(audit_results)
            metrics['completeness'] = self._create_metric_result(
                'audit_completeness', completeness, 'Complétude de l\'audit'
            )
            
            # Précision de détection
            detection_accuracy = self._calculate_detection_accuracy(audit_results)
            metrics['detection_accuracy'] = self._create_metric_result(
                'correction_accuracy', detection_accuracy, 'Précision de détection'
            )
            
            # Couverture de sécurité
            security_coverage = self._calculate_security_coverage(audit_results)
            metrics['security_coverage'] = self._create_metric_result(
                'audit_completeness', security_coverage, 'Couverture sécurité'
            )
            
            # Temps de traitement
            processing_time = audit_results.get('processing_time', 0)
            if processing_time > 0:
                time_efficiency = self._evaluate_processing_time(processing_time)
                metrics['time_efficiency'] = self._create_metric_result(
                    'response_time', time_efficiency, 'Efficacité temporelle'
                )
            
            # Score global audit
            global_score = self._calculate_global_audit_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global d\'audit'
            }
            
            self.logger.info(f"Métriques audit évaluées - Score global: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques audit: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    def evaluate_correction_metrics(self, correction_results: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue les métriques de correction de code"""
        
        metrics = {}
        
        try:
            applied_corrections = correction_results.get('applied_corrections', [])
            corrected_files = correction_results.get('corrected_files', [])
            summary = correction_results.get('summary', {})
            
            # Taux d'application des corrections
            application_rate = self._calculate_correction_application_rate(correction_results)
            metrics['application_rate'] = self._create_metric_result(
                'correction_accuracy', application_rate, 'Taux d\'application corrections'
            )
            
            # Impact des corrections
            impact_score = self._calculate_correction_impact(corrected_files)
            metrics['impact_score'] = self._create_metric_result(
                'correction_accuracy', impact_score, 'Impact des corrections'
            )
            
            # Qualité des corrections
            quality_score = self._evaluate_correction_quality(applied_corrections)
            metrics['quality_score'] = self._create_metric_result(
                'correction_accuracy', quality_score, 'Qualité des corrections'
            )
            
            # Efficacité (corrections vs temps)
            efficiency = self._calculate_correction_efficiency(correction_results)
            metrics['efficiency'] = self._create_metric_result(
                'response_time', efficiency, 'Efficacité des corrections'
            )
            
            # Score global corrections
            global_score = self._calculate_global_correction_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global corrections'
            }
            
            self.logger.info(f"Métriques corrections évaluées - Score: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques corrections: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    def evaluate_documentation_metrics(self, documentation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue les métriques de documentation"""
        
        metrics = {}
        
        try:
            summary = documentation_results.get('summary', {})
            documented_files = documentation_results.get('documented_files', [])
            
            # Taux de couverture documentation
            coverage_rate = self._calculate_documentation_coverage(summary)
            metrics['coverage_rate'] = self._create_metric_result(
                'audit_completeness', coverage_rate, 'Couverture documentation'
            )
            
            # Qualité de la documentation
            quality_score = self._evaluate_documentation_quality(documented_files)
            metrics['quality_score'] = self._create_metric_result(
                'correction_accuracy', quality_score, 'Qualité documentation'
            )
            
            # Complétude des commentaires
            comment_completeness = self._calculate_comment_completeness(documentation_results)
            metrics['comment_completeness'] = self._create_metric_result(
                'audit_completeness', comment_completeness, 'Complétude commentaires'
            )
            
            # Score global documentation
            global_score = self._calculate_global_documentation_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global documentation'
            }
            
            self.logger.info(f"Métriques documentation évaluées - Score: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques documentation: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    def evaluate_test_metrics(self, test_results: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue les métriques de génération de tests"""
        
        metrics = {}
        
        try:
            summary = test_results.get('summary', {})
            generated_tests = test_results.get('generated_tests', [])
            coverage_analysis = test_results.get('coverage_analysis', {})
            
            # Couverture de tests
            coverage_score = self._calculate_test_coverage_score(coverage_analysis)
            metrics['coverage_score'] = self._create_metric_result(
                'audit_completeness', coverage_score, 'Score couverture tests'
            )
            
            # Qualité des tests générés
            test_quality = self._evaluate_generated_test_quality(generated_tests)
            metrics['test_quality'] = self._create_metric_result(
                'correction_accuracy', test_quality, 'Qualité tests générés'
            )
            
            # Complétude de génération
            generation_completeness = self._calculate_test_generation_completeness(summary)
            metrics['generation_completeness'] = self._create_metric_result(
                'audit_completeness', generation_completeness, 'Complétude génération'
            )
            
            # Score global tests
            global_score = self._calculate_global_test_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global tests'
            }
            
            self.logger.info(f"Métriques tests évaluées - Score: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques tests: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    def evaluate_rag_metrics(self, query: str, retrieved_docs: List[Dict[str, Any]], 
                           response: str, expected_topics: List[str] = None) -> Dict[str, Any]:
        """Évalue les métriques RAG (Retrieval-Augmented Generation)"""
        
        metrics = {}
        
        try:
            # Pertinence de récupération
            retrieval_relevance = self._calculate_retrieval_relevance(query, retrieved_docs)
            metrics['retrieval_relevance'] = self._create_metric_result(
                'rag_relevance', retrieval_relevance, 'Pertinence récupération'
            )
            
            # Qualité de génération
            generation_quality = self._evaluate_generation_quality(response, expected_topics or [])
            metrics['generation_quality'] = self._create_metric_result(
                'correction_accuracy', generation_quality, 'Qualité génération'
            )
            
            # Score BLEU approximatif
            bleu_score = self._calculate_approximate_bleu(response, expected_topics or [])
            metrics['bleu_score'] = self._create_metric_result(
                'bleu_score', bleu_score, 'Score BLEU approximatif'
            )
            
            # Score ROUGE approximatif
            rouge_score = self._calculate_approximate_rouge(response, expected_topics or [])
            metrics['rouge_score'] = self._create_metric_result(
                'rouge_score', rouge_score, 'Score ROUGE approximatif'
            )
            
            # Cohérence contextuelle
            contextual_coherence = self._evaluate_contextual_coherence(query, retrieved_docs, response)
            metrics['contextual_coherence'] = self._create_metric_result(
                'rag_relevance', contextual_coherence, 'Cohérence contextuelle'
            )
            
            # Score global RAG
            global_score = self._calculate_global_rag_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global RAG'
            }
            
            self.logger.info(f"Métriques RAG évaluées - Score: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques RAG: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    def evaluate_system_performance(self, execution_time: float, memory_usage: Dict[str, Any],
                                  cpu_usage: float = 0.0) -> Dict[str, Any]:
        """Évalue les métriques de performance système"""
        
        metrics = {}
        
        try:
            # Efficacité temporelle
            time_efficiency = self._evaluate_processing_time(execution_time)
            metrics['time_efficiency'] = self._create_metric_result(
                'response_time', time_efficiency, 'Efficacité temporelle', 
                {'execution_time': execution_time}
            )
            
            # Efficacité mémoire
            memory_efficiency = self._evaluate_memory_efficiency(memory_usage)
            metrics['memory_efficiency'] = self._create_metric_result(
                'memory_efficiency', memory_efficiency, 'Efficacité mémoire',
                {'memory_info': memory_usage}
            )
            
            # Performance CPU (si fournie)
            if cpu_usage > 0:
                cpu_efficiency = self._evaluate_cpu_efficiency(cpu_usage)
                metrics['cpu_efficiency'] = self._create_metric_result(
                    'memory_efficiency', cpu_efficiency, 'Efficacité CPU',
                    {'cpu_usage': cpu_usage}
                )
            
            # Score global performance
            global_score = self._calculate_global_performance_score(metrics)
            metrics['global_score'] = {
                'value': global_score,
                'status': self._get_status_from_score(global_score),
                'description': 'Score global performance'
            }
            
            self.logger.info(f"Métriques performance évaluées - Score: {global_score:.2f}")
        
        except Exception as e:
            self.logger.error(f"Erreur évaluation métriques performance: {e}")
            metrics['error'] = str(e)
        
        return metrics
    
    # Méthodes de calcul spécifiques
    
    def _calculate_audit_completeness(self, audit_results: Dict[str, Any]) -> float:
        """Calcule la complétude de l'audit"""
        expected_checks = [
            'security_issues', 'quality_issues', 'dead_code', 
            'best_practices', 'test_coverage'
        ]
        
        completed_checks = sum(1 for check in expected_checks if audit_results.get(check))
        return completed_checks / len(expected_checks)
    
    def _calculate_detection_accuracy(self, audit_results: Dict[str, Any]) -> float:
        """Calcule la précision de détection des problèmes"""
        summary = audit_results.get('summary', {})
        total_issues = summary.get('total_issues', 0)
        
        if total_issues == 0:
            return 1.0  # Pas de problèmes = parfait
        
        # Évaluation basée sur la distribution des sévérités
        critical = summary.get('critical_issues', 0)
        high = summary.get('high_issues', 0)
        medium = summary.get('medium_issues', 0)
        low = summary.get('low_issues', 0)
        
        # Score pondéré (problèmes graves = meilleure détection)
        weighted_score = (critical * 1.0 + high * 0.8 + medium * 0.6 + low * 0.4) / total_issues
        
        return min(weighted_score, 1.0)
    
    def _calculate_security_coverage(self, audit_results: Dict[str, Any]) -> float:
        """Calcule la couverture d'analyse de sécurité"""
        security_issues = audit_results.get('security_issues', [])
        
        # Types de problèmes de sécurité attendus
        expected_security_checks = [
            'soql_injection', 'sharing_violation', 'permission_check',
            'data_validation', 'authentication'
        ]
        
        detected_types = set()
        for issue in security_issues:
            issue_type = issue.get('type', '')
            if issue_type in expected_security_checks:
                detected_types.add(issue_type)
        
        # Au moins une vérification de sécurité = score minimal
        base_score = 0.5 if security_issues else 0.3
        
        # Bonus pour variété des vérifications
        variety_bonus = len(detected_types) / len(expected_security_checks) * 0.5
        
        return min(base_score + variety_bonus, 1.0)
    
    def _calculate_correction_application_rate(self, correction_results: Dict[str, Any]) -> float:
        """Calcule le taux d'application des corrections"""
        applied_corrections = correction_results.get('applied_corrections', [])
        summary = correction_results.get('summary', {})
        
        total_corrections = summary.get('total_corrections', len(applied_corrections))
        successful_corrections = len([c for c in applied_corrections if c.get('applied', False)])
        
        if total_corrections == 0:
            return 0.0
        
        return successful_corrections / total_corrections
    
    def _calculate_correction_impact(self, corrected_files: List[Dict[str, Any]]) -> float:
        """Calcule l'impact des corrections"""
        if not corrected_files:
            return 0.0
        
        total_changes = sum(
            file_info.get('lines_added', 0) + 
            file_info.get('lines_removed', 0) + 
            file_info.get('lines_modified', 0)
            for file_info in corrected_files
        )
        
        # Normalisation basée sur le nombre de fichiers et changements
        avg_changes_per_file = total_changes / len(corrected_files)
        
        # Score basé sur l'ampleur des changements (plus de changements = plus d'impact)
        if avg_changes_per_file == 0:
            return 0.0
        elif avg_changes_per_file < 5:
            return 0.3
        elif avg_changes_per_file < 20:
            return 0.6
        elif avg_changes_per_file < 50:
            return 0.8
        else:
            return 1.0
    
    def _evaluate_correction_quality(self, applied_corrections: List[Dict[str, Any]]) -> float:
        """Évalue la qualité des corrections appliquées"""
        if not applied_corrections:
            return 0.0
        
        quality_scores = []
        
        for correction in applied_corrections:
            correction_type = correction.get('type', '')
            description = correction.get('description', '')
            
            # Score basé sur le type de correction
            type_score = {
                'security_fix': 1.0,
                'quality_fix': 0.8,
                'dead_code_removal': 0.7,
                'llm_improvement': 0.6,
                'style_fix': 0.4
            }.get(correction_type, 0.5)
            
            # Bonus pour description détaillée
            desc_bonus = 0.1 if len(description) > 20 else 0.0
            
            quality_scores.append(min(type_score + desc_bonus, 1.0))
        
        return sum(quality_scores) / len(quality_scores)
    
    def _calculate_correction_efficiency(self, correction_results: Dict[str, Any]) -> float:
        """Calcule l'efficacité des corrections (corrections/temps)"""
        summary = correction_results.get('summary', {})
        total_corrections = summary.get('total_corrections', 0)
        execution_time = correction_results.get('execution_time', 60)  # 60s par défaut
        
        if execution_time == 0 or total_corrections == 0:
            return 0.0
        
        corrections_per_second = total_corrections / execution_time
        
        # Normalisation (1 correction/seconde = score parfait)
        return min(corrections_per_second, 1.0)
    
    def _calculate_retrieval_relevance(self, query: str, retrieved_docs: List[Dict[str, Any]]) -> float:
        """Calcule la pertinence de récupération RAG"""
        if not retrieved_docs:
            return 0.0
        
        query_words = set(query.lower().split())
        relevance_scores = []
        
        for doc in retrieved_docs:
            content = doc.get('content', '')
            score = doc.get('score', 0.5)
            
            # Analyse de pertinence basée sur les mots-clés
            content_words = set(content.lower().split())
            word_overlap = len(query_words.intersection(content_words)) / len(query_words)
            
            # Score combiné
            combined_score = (score + word_overlap) / 2
            relevance_scores.append(combined_score)
        
        return sum(relevance_scores) / len(relevance_scores)
    
    def _evaluate_generation_quality(self, response: str, expected_topics: List[str]) -> float:
        """Évalue la qualité de génération"""
        if not response or not response.strip():
            return 0.0
        
        response_lower = response.lower()
        quality_score = 0.0
        
        # Longueur appropriée (ni trop court ni trop long)
        length_score = self._evaluate_response_length(response)
        quality_score += length_score * 0.3
        
        # Présence de mots-clés pertinents
        keyword_score = self._evaluate_keyword_presence(response_lower)
        quality_score += keyword_score * 0.4
        
        # Couverture des sujets attendus
        if expected_topics:
            topic_coverage = sum(1 for topic in expected_topics if topic.lower() in response_lower)
            topic_score = topic_coverage / len(expected_topics)
            quality_score += topic_score * 0.3
        else:
            quality_score += 0.3  # Bonus par défaut si pas de sujets spécifiés
        
        return min(quality_score, 1.0)
    
    def _calculate_approximate_bleu(self, response: str, reference_texts: List[str]) -> float:
        """Calcule un score BLEU approximatif"""
        if not response or not reference_texts:
            return 0.0
        
        response_words = response.lower().split()
        
        if not response_words:
            return 0.0
        
        # BLEU simplifié basé sur la présence de n-grammes
        bleu_scores = []
        
        for ref_text in reference_texts:
            ref_words = ref_text.lower().split()
            
            if not ref_words:
                continue
            
            # Unigrams (1-gram)
            response_unigrams = set(response_words)
            ref_unigrams = set(ref_words)
            unigram_overlap = len(response_unigrams.intersection(ref_unigrams))
            unigram_score = unigram_overlap / len(response_unigrams) if response_unigrams else 0
            
            # Bigrams (2-grams)
            response_bigrams = set(zip(response_words[:-1], response_words[1:]))
            ref_bigrams = set(zip(ref_words[:-1], ref_words[1:]))
            bigram_overlap = len(response_bigrams.intersection(ref_bigrams))
            bigram_score = bigram_overlap / len(response_bigrams) if response_bigrams else 0
            
            # Score BLEU approximatif (moyenne géométrique simplifiée)
            combined_score = (unigram_score + bigram_score) / 2
            bleu_scores.append(combined_score)
        
        return sum(bleu_scores) / len(bleu_scores) if bleu_scores else 0.0
    
    def _calculate_approximate_rouge(self, response: str, reference_texts: List[str]) -> float:
        """Calcule un score ROUGE approximatif"""
        if not response or not reference_texts:
            return 0.0
        
        response_words = set(response.lower().split())
        
        rouge_scores = []
        
        for ref_text in reference_texts:
            ref_words = set(ref_text.lower().split())
            
            if not ref_words:
                continue
            
            # ROUGE-1 (recall basé sur unigrams)
            overlap = len(response_words.intersection(ref_words))
            rouge_score = overlap / len(ref_words) if ref_words else 0
            rouge_scores.append(rouge_score)
        
        return sum(rouge_scores) / len(rouge_scores) if rouge_scores else 0.0
    
    def _evaluate_contextual_coherence(self, query: str, retrieved_docs: List[Dict[str, Any]], 
                                     response: str) -> float:
        """Évalue la cohérence contextuelle"""
        if not all([query, retrieved_docs, response]):
            return 0.0
        
        # Analyse de cohérence basée sur la continuité thématique
        query_concepts = self._extract_key_concepts(query)
        doc_concepts = []
        
        for doc in retrieved_docs:
            content = doc.get('content', '')
            doc_concepts.extend(self._extract_key_concepts(content))
        
        response_concepts = self._extract_key_concepts(response)
        
        # Score de cohérence basé sur les concepts partagés
        query_doc_overlap = len(set(query_concepts).intersection(set(doc_concepts)))
        doc_response_overlap = len(set(doc_concepts).intersection(set(response_concepts)))
        
        query_doc_score = query_doc_overlap / len(query_concepts) if query_concepts else 0
        doc_response_score = doc_response_overlap / len(doc_concepts) if doc_concepts else 0
        
        return (query_doc_score + doc_response_score) / 2
    
    def _extract_key_concepts(self, text: str) -> List[str]:
        """Extrait les concepts clés d'un texte"""
        text_lower = text.lower()
        concepts = []
        
        # Extraction basée sur les patterns et mots-clés définis
        for category, keywords in self.text_patterns.items():
            for keyword in keywords:
                if keyword in text_lower:
                    concepts.append(keyword)
        
        # Extraction des mots significatifs (plus de 3 caractères, pas de stop words)
        stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        words = re.findall(r'\b\w{4,}\b', text_lower)
        concepts.extend([word for word in words if word not in stop_words])
        
        return list(set(concepts))
    
    def _evaluate_response_length(self, response: str) -> float:
        """Évalue si la longueur de réponse est appropriée"""
        length = len(response.split())
        
        if length < 10:
            return 0.2  # Trop court
        elif length < 50:
            return 0.8  # Correct mais court
        elif length < 200:
            return 1.0  # Longueur optimale
        elif length < 500:
            return 0.8  # Un peu long mais acceptable
        else:
            return 0.4  # Trop long
    
    def _evaluate_keyword_presence(self, response: str) -> float:
        """Évalue la présence de mots-clés pertinents"""
        keyword_counts = {}
        total_keywords = 0
        
        for category, keywords in self.text_patterns.items():
            category_count = sum(1 for keyword in keywords if keyword in response)
            keyword_counts[category] = category_count
            total_keywords += len(keywords)
        
        total_found = sum(keyword_counts.values())
        
        return total_found / total_keywords if total_keywords > 0 else 0.0
    
    def _evaluate_processing_time(self, execution_time: float) -> float:
        """Évalue l'efficacité temporelle (inverse du temps)"""
        if execution_time <= 0:
            return 1.0
        
        # Score inversement proportionnel au temps
        if execution_time <= 10:
            return 1.0
        elif execution_time <= 30:
            return 0.8
        elif execution_time <= 60:
            return 0.6
        elif execution_time <= 120:
            return 0.4
        else:
            return 0.2
    
    def _evaluate_memory_efficiency(self, memory_usage: Dict[str, Any]) -> float:
        """Évalue l'efficacité mémoire"""
        usage_percent = memory_usage.get('percent', 50)
        
        # Score basé sur l'utilisation mémoire (moins = mieux)
        if usage_percent <= 50:
            return 1.0
        elif usage_percent <= 70:
            return 0.8
        elif usage_percent <= 85:
            return 0.6
        elif usage_percent <= 95:
            return 0.3
        else:
            return 0.1
    
    def _evaluate_cpu_efficiency(self, cpu_usage: float) -> float:
        """Évalue l'efficacité CPU"""
        if cpu_usage <= 30:
            return 1.0
        elif cpu_usage <= 50:
            return 0.8
        elif cpu_usage <= 70:
            return 0.6
        elif cpu_usage <= 85:
            return 0.4
        else:
            return 0.2
    
    # Méthodes de calcul des scores globaux
    
    def _calculate_global_audit_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global d'audit"""
        scores = []
        
        if 'completeness' in metrics:
            scores.append(metrics['completeness']['value'] * 0.3)
        if 'detection_accuracy' in metrics:
            scores.append(metrics['detection_accuracy']['value'] * 0.3)
        if 'security_coverage' in metrics:
            scores.append(metrics['security_coverage']['value'] * 0.4)
        
        return sum(scores) if scores else 0.0
    
    def _calculate_global_correction_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global de correction"""
        scores = []
        
        if 'application_rate' in metrics:
            scores.append(metrics['application_rate']['value'] * 0.4)
        if 'impact_score' in metrics:
            scores.append(metrics['impact_score']['value'] * 0.3)
        if 'quality_score' in metrics:
            scores.append(metrics['quality_score']['value'] * 0.3)
        
        return sum(scores) if scores else 0.0
    
    def _calculate_global_documentation_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global de documentation"""
        scores = []
        
        if 'coverage_rate' in metrics:
            scores.append(metrics['coverage_rate']['value'] * 0.4)
        if 'quality_score' in metrics:
            scores.append(metrics['quality_score']['value'] * 0.4)
        if 'comment_completeness' in metrics:
            scores.append(metrics['comment_completeness']['value'] * 0.2)
        
        return sum(scores) if scores else 0.0
    
    def _calculate_global_test_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global de tests"""
        scores = []
        
        if 'coverage_score' in metrics:
            scores.append(metrics['coverage_score']['value'] * 0.5)
        if 'test_quality' in metrics:
            scores.append(metrics['test_quality']['value'] * 0.3)
        if 'generation_completeness' in metrics:
            scores.append(metrics['generation_completeness']['value'] * 0.2)
        
        return sum(scores) if scores else 0.0
    
    def _calculate_global_rag_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global RAG"""
        scores = []
        
        if 'retrieval_relevance' in metrics:
            scores.append(metrics['retrieval_relevance']['value'] * 0.3)
        if 'generation_quality' in metrics:
            scores.append(metrics['generation_quality']['value'] * 0.3)
        if 'contextual_coherence' in metrics:
            scores.append(metrics['contextual_coherence']['value'] * 0.2)
        if 'bleu_score' in metrics:
            scores.append(metrics['bleu_score']['value'] * 0.1)
        if 'rouge_score' in metrics:
            scores.append(metrics['rouge_score']['value'] * 0.1)
        
        return sum(scores) if scores else 0.0
    
    def _calculate_global_performance_score(self, metrics: Dict[str, Any]) -> float:
        """Calcule le score global de performance"""
        scores = []
        
        if 'time_efficiency' in metrics:
            scores.append(metrics['time_efficiency']['value'] * 0.4)
        if 'memory_efficiency' in metrics:
            scores.append(metrics['memory_efficiency']['value'] * 0.4)
        if 'cpu_efficiency' in metrics:
            scores.append(metrics['cpu_efficiency']['value'] * 0.2)
        
        return sum(scores) if scores else 0.0
    
    # Méthodes utilitaires
    
    def _create_metric_result(self, metric_type: str, value: float, description: str, 
                            details: Dict[str, Any] = None) -> Dict[str, Any]:
        """Crée un résultat de métrique standardisé"""
        thresholds = self.quality_thresholds.get(metric_type, {
            'excellent': 0.9, 'good': 0.7, 'acceptable': 0.5
        })
        
        status = self._determine_status(value, thresholds)
        
        result = {
            'value': value,
            'status': status,
            'description': description,
            'thresholds': thresholds,
            'timestamp': datetime.now().isoformat()
        }
        
        if details:
            result['details'] = details
        
        # Ajout à l'historique
        metric_result = MetricResult(
            name=metric_type,
            value=value,
            threshold=thresholds.get('acceptable', 0.5),
            status=status,
            details=details or {},
            timestamp=datetime.now()
        )
        self.metrics_history.append(metric_result)
        
        return result
    
    def _determine_status(self, value: float, thresholds: Dict[str, float]) -> str:
        """Détermine le statut basé sur la valeur et les seuils"""
        if value >= thresholds.get('excellent', 0.9):
            return 'excellent'
        elif value >= thresholds.get('good', 0.7):
            return 'good'
        elif value >= thresholds.get('acceptable', 0.5):
            return 'acceptable'
        else:
            return 'poor'
    
    def _get_status_from_score(self, score: float) -> str:
        """Convertit un score numérique en statut"""
        if score >= 0.9:
            return 'excellent'
        elif score >= 0.7:
            return 'good'
        elif score >= 0.5:
            return 'acceptable'
        else:
            return 'poor'
    
    def get_metrics_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Retourne un résumé des métriques récentes"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return {'message': 'Aucune métrique récente'}
        
        # Statistiques par type
        metrics_by_type = {}
        for metric in recent_metrics:
            if metric.name not in metrics_by_type:
                metrics_by_type[metric.name] = []
            metrics_by_type[metric.name].append(metric.value)
        
        summary = {
            'period_hours': hours,
            'total_evaluations': len(recent_metrics),
            'metrics_by_type': {}
        }
        
        for metric_type, values in metrics_by_type.items():
            summary['metrics_by_type'][metric_type] = {
                'count': len(values),
                'average': statistics.mean(values),
                'min': min(values),
                'max': max(values),
                'median': statistics.median(values)
            }
        
        return summary
    
    def clear_metrics_history(self, days_old: int = 7):
        """Nettoie l'historique des métriques anciennes"""
        cutoff_time = datetime.now() - timedelta(days=days_old)
        
        initial_count = len(self.metrics_history)
        self.metrics_history = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        cleared_count = initial_count - len(self.metrics_history)
        self.logger.info(f"Historique nettoyé: {cleared_count} métriques supprimées")
        
        return cleared_count
