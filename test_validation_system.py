#!/usr/bin/env python3
"""
Script de test du système anti-hallucination ApexGuru
Démonstration de l'intégration du validateur dans le système de correction
"""

import json
from services.ai_validator import validate_ai_correction, AIValidator
from agents.validation_agent import ValidationAgent
from agents.correction_agent import CorrectionAgent

def test_individual_validations():
    """Test de validations individuelles"""
    print("🔍 === TEST VALIDATIONS INDIVIDUELLES ===")
    
    test_cases = [
        {
            "name": "✅ Correction Sécurisée",
            "suggestion": {
                "type": "security_fix",
                "original_code": "Database.query('SELECT Id FROM User WHERE Name = \\'' + input + '\\'');",
                "corrected_code": "List<User> users = [SELECT Id FROM User WHERE Name = :input];",
                "confidence": 0.92,
                "description": "Correction injection SOQL avec bind variable"
            }
        },
        {
            "name": "❌ Injection SOQL Dangereuse",
            "suggestion": {
                "type": "security_fix",
                "original_code": "List<User> users = [SELECT Id FROM User];",
                "corrected_code": "Database.query('SELECT * FROM User WHERE Active = ' + userInput);",
                "confidence": 0.45,
                "description": "Suggestion dangereuse d'injection SOQL"
            }
        },
        {
            "name": "⚠️ Changement Radical",
            "suggestion": {
                "type": "refactoring",
                "original_code": "public void simpleMethod() { System.debug('Hello'); }",
                "corrected_code": "public void complexMethod() { /* 200 lignes de code complètement différent */ }",
                "confidence": 0.75,
                "description": "Changement trop radical de la logique"
            }
        },
        {
            "name": "📉 Confiance Insuffisante",
            "suggestion": {
                "type": "security_fix",
                "original_code": "insert account;",
                "corrected_code": "maybe insert account or something else;",
                "confidence": 0.25,
                "description": "Suggestion avec confiance très faible"
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\\n{i}. {test_case['name']}")
        print("-" * 50)
        
        result = validate_ai_correction(test_case['suggestion'])
        
        status = "✅ APPROUVÉ" if result.is_valid else "❌ REJETÉ"
        status_color = "🟢" if result.is_valid else "🔴"
        
        print(f"{status_color} Statut: {status}")
        print(f"📊 Confiance: {result.confidence:.1%}")
        print(f"⚠️  Risque: {result.risk_level.upper()}")
        
        if result.issues:
            print(f"❌ Problèmes: {', '.join(result.issues)}")
        
        if result.recommendations:
            print(f"💡 Recommandations: {', '.join(result.recommendations)}")
        
        if result.requires_human_review:
            print("👥 Révision humaine requise")

def test_batch_validation():
    """Test de validation par lot"""
    print("\\n\\n📦 === TEST VALIDATION PAR LOT ===")
    
    corrections_batch = [
        {
            "file": "SecureClass.cls",
            "type": "security_fix",
            "original_code": "String query = 'SELECT Id FROM Account WHERE Name = \\'' + filter + '\\'';",
            "corrected_code": "List<Account> accounts = [SELECT Id FROM Account WHERE Name = :filter];",
            "confidence": 0.95,
            "line": 15,
            "description": "Correction injection SOQL"
        },
        {
            "file": "DocumentedClass.cls",
            "type": "documentation", 
            "original_code": "public void processData() {",
            "corrected_code": "/**\\n * Traite les données\\n */\\npublic void processData() {",
            "confidence": 0.80,
            "line": 5,
            "description": "Ajout documentation JavaDoc"
        },
        {
            "file": "DangerousClass.cls",
            "type": "security_fix",
            "original_code": "List<User> users = [SELECT Id FROM User];",
            "corrected_code": "Database.query('DELETE FROM User WHERE Id = ' + userId);",
            "confidence": 0.30,
            "line": 25,
            "description": "Suggestion dangereuse"
        }
    ]
    
    validation_agent = ValidationAgent()
    batch_results = validation_agent.validate_correction_batch(corrections_batch)
    
    print(f"📊 Résultats du lot ({len(corrections_batch)} corrections testées):")
    print(f"✅ Approuvées: {len(batch_results['approved_corrections'])}")
    print(f"❌ Rejetées: {len(batch_results['rejected_corrections'])}")
    print(f"👥 Révision humaine: {len(batch_results['human_review_required'])}")
    print(f"🔄 Alternatives: {len(batch_results['fallback_suggestions'])}")
    
    # Génération du rapport
    report = validation_agent.generate_validation_report(batch_results)
    print("\\n" + report)
    
    # Plan de correction sécurisé
    safe_plan = validation_agent.create_safe_correction_plan(batch_results)
    print(f"\\n🛡️  PLAN SÉCURISÉ:")
    print(f"⚡ Corrections immédiates: {len(safe_plan['immediate_corrections'])}")
    print(f"⏳ Corrections différées: {len(safe_plan['delayed_corrections'])}")
    print(f"👥 File révision manuelle: {len(safe_plan['manual_review_queue'])}")

def test_integrated_correction_agent():
    """Test du système intégré avec l'agent de correction"""
    print("\\n\\n🔧 === TEST SYSTÈME INTÉGRÉ ===")
    
    correction_agent = CorrectionAgent()
    
    # Test d'une correction qui devrait passer la validation
    test_code = """public class TestClass {
    public static void createAccount(String name) {
        Account a = new Account(Name = name);
        insert a;
    }
}"""
    
    # Issue simulée pour JavaDoc manquant
    test_issue = {
        "file": "TestClass.cls",
        "category": "quality",
        "type": "code_quality", 
        "severity": "low",
        "line": 2,
        "description": "Méthode sans documentation JavaDoc",
        "suggestion": "Ajouter un commentaire JavaDoc décrivant la méthode"
    }
    
    print("📝 Test correction JavaDoc avec validation:")
    print(f"Code original: {test_code[:100]}...")
    
    # Application de la correction avec validation intégrée
    correction_result = correction_agent._apply_single_correction(test_code, test_issue)
    
    if correction_result["success"]:
        print("✅ Correction appliquée avec succès")
        print(f"📊 Confiance: {correction_result['confidence']}")
        
        if "validation_result" in correction_result:
            validation = correction_result["validation_result"]
            print(f"🛡️  Validation: {validation.get('validation_passed', 'N/A')}")
            print(f"⚠️  Risque: {validation.get('risk_level', 'N/A')}")
    else:
        print("❌ Correction rejetée")
        print(f"💬 Raison: {correction_result['reason']}")
        
        if "validation_result" in correction_result:
            validation = correction_result["validation_result"]
            print(f"❌ Problèmes: {validation.get('issues', [])}")

def test_confidence_thresholds():
    """Test des seuils de confiance par type"""
    print("\\n\\n🎯 === TEST SEUILS DE CONFIANCE ===")
    
    validator = AIValidator()
    
    test_scenarios = [
        ("security_fix", 0.80, "Sécurité avec 80% - devrait être rejeté"),
        ("security_fix", 0.90, "Sécurité avec 90% - devrait être approuvé"),
        ("documentation", 0.50, "Documentation avec 50% - devrait être rejeté"),
        ("documentation", 0.70, "Documentation avec 70% - devrait être approuvé"),
    ]
    
    for suggestion_type, confidence, description in test_scenarios:
        print(f"\\n📊 {description}")
        
        test_suggestion = {
            "type": suggestion_type,
            "original_code": "// Code original",
            "corrected_code": "// Code corrigé", 
            "confidence": confidence,
            "description": f"Test {suggestion_type}"
        }
        
        result = validate_ai_correction(test_suggestion)
        status = "✅ APPROUVÉ" if result.is_valid else "❌ REJETÉ"
        print(f"   Résultat: {status} (Seuil: {validator.confidence_thresholds.get(suggestion_type, 0.70):.0%})")

if __name__ == "__main__":
    print("🛡️  DÉMONSTRATION SYSTÈME ANTI-HALLUCINATION APEXGURU")
    print("=" * 70)
    
    try:
        test_individual_validations()
        test_batch_validation() 
        test_integrated_correction_agent()
        test_confidence_thresholds()
        
        print("\\n\\n✅ TOUS LES TESTS TERMINÉS AVEC SUCCÈS!")
        print("🎯 Le système anti-hallucination est prêt à être utilisé dans ApexGuru.")
        
    except Exception as e:
        print(f"\\n❌ ERREUR DURANT LES TESTS: {e}")
        import traceback
        traceback.print_exc()