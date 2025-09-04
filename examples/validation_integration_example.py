"""
Exemple d'intégration du système anti-hallucination dans ApexGuru
Démontre comment utiliser les garde-fous pour valider les suggestions d'IA
"""

from services.ai_validator import validate_ai_correction, ValidationLevel
from agents.validation_agent import ValidationAgent

def example_correction_with_validation():
    """Exemple d'utilisation du validateur avec une correction"""
    
    # Exemple de suggestion d'IA à valider
    ai_suggestion = {
        "type": "security_fix",
        "original_code": """
public class UnsafeClass {
    public static List<Account> getAccounts(String filter) {
        String query = 'SELECT Id, Name FROM Account WHERE Name LIKE \\'' + filter + '%\\'';
        return Database.query(query);
    }
}""",
        "corrected_code": """
public class UnsafeClass {
    public static List<Account> getAccounts(String filter) {
        String safeFilter = String.escapeSingleQuotes(filter);
        return [SELECT Id, Name FROM Account WHERE Name LIKE :safeFilter];
    }
}""",
        "confidence": 0.87,
        "description": "Correction injection SOQL avec échappement et bind variable"
    }
    
    # Validation de la suggestion
    validation_result = validate_ai_correction(ai_suggestion)
    
    print("🔍 RÉSULTAT DE VALIDATION:")
    print(f"✅ Valide: {validation_result.is_valid}")
    print(f"📊 Confiance: {validation_result.confidence:.2f}")
    print(f"⚠️ Niveau de risque: {validation_result.risk_level}")
    
    if validation_result.issues:
        print("❌ Problèmes détectés:")
        for issue in validation_result.issues:
            print(f"  • {issue}")
    
    if validation_result.recommendations:
        print("💡 Recommandations:")
        for rec in validation_result.recommendations:
            print(f"  • {rec}")
    
    return validation_result

def example_batch_validation():
    """Exemple de validation par lot avec l'agent de validation"""
    
    # Lot de corrections à valider
    corrections_batch = [
        {
            "file": "InsecureClass.cls",
            "type": "security_fix",
            "original_code": "String query = 'SELECT Id FROM User WHERE Name = \\'' + input + '\\''';",
            "corrected_code": "List<User> users = [SELECT Id FROM User WHERE Name = :input];",
            "confidence": 0.92,
            "line": 15
        },
        {
            "file": "UndocumentedClass.cls", 
            "type": "documentation",
            "original_code": "public void processData() {",
            "corrected_code": "/**\\n * Traite les données utilisateur\\n */\\npublic void processData() {",
            "confidence": 0.73,
            "line": 5
        },
        {
            "file": "BadLoop.cls",
            "type": "performance",
            "original_code": "for(Account a : accounts) { insert new Contact(AccountId = a.Id); }",
            "corrected_code": "List<Contact> contacts = new List<Contact>(); for(Account a : accounts) { contacts.add(new Contact(AccountId = a.Id)); } insert contacts;",
            "confidence": 0.65,
            "line": 23
        }
    ]
    
    # Validation par lot
    validation_agent = ValidationAgent()
    batch_results = validation_agent.validate_correction_batch(corrections_batch)
    
    # Génération du rapport
    report = validation_agent.generate_validation_report(batch_results)
    print(report)
    
    # Création d'un plan de correction sécurisé
    safe_plan = validation_agent.create_safe_correction_plan(batch_results)
    
    print("\n🛡️ PLAN DE CORRECTION SÉCURISÉ:")
    print(f"• Corrections immédiates: {len(safe_plan['immediate_corrections'])}")
    print(f"• Corrections différées: {len(safe_plan['delayed_corrections'])}")
    print(f"• Révision manuelle: {len(safe_plan['manual_review_queue'])}")
    
    return batch_results, safe_plan

def example_integration_with_coordinator():
    """Exemple d'intégration avec le coordinateur principal"""
    
    # Simulation d'intégration dans le workflow principal
    class EnhancedCorrectionAgent:
        def __init__(self):
            self.validation_agent = ValidationAgent()
        
        def apply_corrections_with_validation(self, corrections):
            """Applique les corrections avec validation préalable"""
            
            # 1. Validation du lot
            validation_results = self.validation_agent.validate_correction_batch(corrections)
            
            # 2. Création du plan sécurisé
            safe_plan = self.validation_agent.create_safe_correction_plan(validation_results)
            
            # 3. Application progressive des corrections
            results = {
                "immediate_applied": [],
                "delayed_scheduled": [],
                "manual_review_created": [],
                "rejected": []
            }
            
            # Application immédiate des corrections sûres
            for correction in safe_plan["immediate_corrections"]:
                try:
                    # Simulation d'application
                    print(f"✅ Correction appliquée: {correction['file']}:{correction['line']}")
                    results["immediate_applied"].append(correction)
                except Exception as e:
                    print(f"❌ Erreur application: {e}")
                    results["rejected"].append(correction)
            
            # Programmation des corrections différées
            for correction in safe_plan["delayed_corrections"]:
                print(f"⏳ Correction programmée: {correction['file']}:{correction['line']}")
                results["delayed_scheduled"].append(correction)
            
            # Création des tâches de révision manuelle
            for correction in safe_plan["manual_review_queue"]:
                print(f"👥 Révision manuelle: {correction['file']}:{correction['line']}")
                results["manual_review_created"].append(correction)
            
            return results
    
    # Test de l'intégration
    enhanced_agent = EnhancedCorrectionAgent()
    
    test_corrections = [
        {"file": "Test.cls", "line": 10, "type": "security_fix", "confidence": 0.95},
        {"file": "Test2.cls", "line": 20, "type": "documentation", "confidence": 0.50}
    ]
    
    integration_results = enhanced_agent.apply_corrections_with_validation(test_corrections)
    
    print("\n🔗 RÉSULTATS D'INTÉGRATION:")
    for category, items in integration_results.items():
        print(f"• {category}: {len(items)} corrections")
    
    return integration_results

if __name__ == "__main__":
    print("🛡️ DÉMONSTRATION DU SYSTÈME ANTI-HALLUCINATION")
    print("=" * 60)
    
    print("\n1️⃣ VALIDATION INDIVIDUELLE:")
    example_correction_with_validation()
    
    print("\n2️⃣ VALIDATION PAR LOT:")
    example_batch_validation()
    
    print("\n3️⃣ INTÉGRATION AVEC COORDINATEUR:")
    example_integration_with_coordinator()
    
    print("\n✅ Démonstration terminée !")