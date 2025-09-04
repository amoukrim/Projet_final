# 🛡️ Guide Anti-Hallucination ApexGuru

## Vue d'ensemble

Le système anti-hallucination d'ApexGuru implémente des garde-fous multicouches pour valider les suggestions d'IA et éviter les corrections dangereuses ou incorrectes. Le système fonctionne de manière transparente et automatique pendant le processus d'audit.

## Architecture de Validation

### 🏗️ Composants Principaux

```
AIValidator (Cœur de validation)
├── Validation Syntaxique
├── Validation Sémantique  
├── Validation Sécurité
├── Validation Confiance
└── Validation Conformité Apex

ValidationAgent (Coordinateur)
├── Validation par lot
├── Génération de plans sécurisés
├── Reporting automatique
└── Statistiques globales
```

### 🔍 Niveaux de Validation

1. **SYNTAX** - Vérification syntaxique de base
2. **SEMANTIC** - Cohérence sémantique et préservation du sens
3. **SECURITY** - Impact sécurité et patterns dangereux
4. **PERFORMANCE** - Conformité aux bonnes pratiques Apex
5. **HUMAN** - Révision humaine requise

## Seuils de Confiance

### 🎯 Par Type d'Opération

```python
confidence_thresholds = {
    "security_fix": 0.85,      # Seuil élevé pour sécurité
    "code_generation": 0.75,   # Seuil moyen pour génération
    "documentation": 0.60,     # Seuil bas pour documentation
    "refactoring": 0.80        # Seuil élevé pour refactoring
}
```

### 📊 Niveaux de Risque

- **🟢 LOW** : Corrections sûres, application immédiate
- **🟡 MEDIUM** : Corrections modérées, application différée
- **🟠 HIGH** : Corrections risquées, révision recommandée
- **🔴 CRITICAL** : Corrections dangereuses, révision obligatoire

## Patterns de Sécurité

### ⚠️ Patterns Dangereux Détectés

```apex
// ❌ DANGEREUX - runAs avec null
System.runAs(null);

// ❌ DANGEREUX - Injection SOQL potentielle
Database.query('SELECT Id FROM User WHERE Name = \'' + input + '\'');

// ❌ DANGEREUX - DELETE non sécurisé
delete [SELECT Id FROM Account];

// ❌ DANGEREUX - Performance dégradée
Schema.getGlobalDescribe().get('Account');
```

### ✅ Corrections Sécurisées

```apex
// ✅ SÉCURISÉ - Bind variables
List<User> users = [SELECT Id FROM User WHERE Name = :input];

// ✅ SÉCURISÉ - Échappement
String safe = String.escapeSingleQuotes(input);

// ✅ SÉCURISÉ - Contrôles CRUD/FLS
if(Schema.sObjectType.Account.isDeletable()) {
    delete accountsToDelete;
}
```

## Utilisation Pratique

### 🔧 Validation Individuelle

```python
from services.ai_validator import validate_ai_correction

# Suggestion d'IA à valider
suggestion = {
    "type": "security_fix",
    "original_code": "String query = 'SELECT Id FROM User WHERE Name = \\'' + input + '\\'';",
    "corrected_code": "List<User> users = [SELECT Id FROM User WHERE Name = :input];",
    "confidence": 0.87
}

# Validation
result = validate_ai_correction(suggestion)

if result.is_valid:
    print("✅ Correction approuvée")
else:
    print("❌ Correction rejetée:", result.issues)
```

### 📦 Validation par Lot

```python
from agents.validation_agent import ValidationAgent

agent = ValidationAgent()

# Validation d'un lot de corrections
batch_results = agent.validate_correction_batch(corrections)

# Génération d'un plan sécurisé
safe_plan = agent.create_safe_correction_plan(batch_results)

# Rapport détaillé
report = agent.generate_validation_report(batch_results)
print(report)
```

## Métriques et Monitoring

### 📈 Indicateurs Clés

- **Taux d'approbation** : Pourcentage de corrections approuvées
- **Confiance moyenne** : Score de confiance moyen
- **Distribution des risques** : Répartition par niveau de risque
- **Taux de révision humaine** : Pourcentage nécessitant une révision

### 📊 Exemple de Rapport

```
🛡️ RAPPORT DE VALIDATION ANTI-HALLUCINATION
════════════════════════════════════════════

📊 RÉSUMÉ GÉNÉRAL:
• Total corrections analysées: 15
• ✅ Approuvées automatiquement: 10 (66.7%)
• ❌ Rejetées: 2 (13.3%)
• 👥 Révision humaine requise: 3 (20.0%)

📈 MÉTRIQUES QUALITÉ:
• Taux d'approbation: 66.7%
• Confiance moyenne: 78.5%

🚨 DISTRIBUTION DES RISQUES:
• 🟢 LOW: 8 (53.3%)
• 🟡 MEDIUM: 4 (26.7%)
• 🟠 HIGH: 2 (13.3%)
• 🔴 CRITICAL: 1 (6.7%)
```

## Configuration et Personnalisation

### ⚙️ Ajustement des Seuils

```python
# Modification des seuils de confiance
validator = AIValidator()
validator.confidence_thresholds["security_fix"] = 0.90  # Plus strict
validator.confidence_thresholds["documentation"] = 0.50  # Plus permissif
```

### 🔍 Patterns Personnalisés

```python
# Ajout de patterns dangereux spécifiques
validator.dangerous_patterns.append(r"Password\s*=\s*['\"][^'\"]*['\"]")

# Ajout de vérifications Apex personnalisées
validator.apex_requirements["custom_check"] = r"@isTest.*class.*Test"
```

## Intégration avec les Agents

### 🤝 Workflow Intégré

```python
class EnhancedCorrectionAgent:
    def __init__(self):
        self.validation_agent = ValidationAgent()
    
    def apply_corrections_safely(self, corrections):
        # 1. Validation préalable
        validation_results = self.validation_agent.validate_correction_batch(corrections)
        
        # 2. Plan sécurisé
        safe_plan = self.validation_agent.create_safe_correction_plan(validation_results)
        
        # 3. Application progressive
        # - Corrections immédiates (risque faible)
        # - Corrections différées (risque modéré)
        # - Queue de révision manuelle (risque élevé)
        
        return self._execute_safe_plan(safe_plan)
```

## Bonnes Pratiques

### ✅ Recommandations

1. **Toujours valider** les corrections de sécurité
2. **Sauvegarder** avant d'appliquer des corrections
3. **Monitorer** les taux d'approbation et ajuster les seuils
4. **Réviser manuellement** les corrections à risque élevé
5. **Tester** le code corrigé avant déploiement

### ❌ À Éviter

1. **Ne pas ignorer** les avertissements de validation
2. **Ne pas abaisser** arbitrairement les seuils de confiance
3. **Ne pas appliquer** les corrections critiques sans révision
4. **Ne pas négliger** les métriques de validation
5. **Ne pas désactiver** la validation en production

## Dépannage

### 🔍 Problèmes Courants

**Taux d'approbation faible (<50%)**
- Réviser les prompts d'IA
- Ajuster les seuils de confiance
- Améliorer la qualité des données d'entraînement

**Trop de révisions humaines (>30%)**
- Optimiser les seuils de validation
- Améliorer la précision des modèles d'IA
- Affiner les patterns de détection

**Risques critiques fréquents**
- Réviser les règles de sécurité
- Améliorer la formation des modèles
- Implémenter des contrôles supplémentaires

---

**🛡️ Le système anti-hallucination garantit la fiabilité et la sécurité des corrections automatiques d'ApexGuru.**