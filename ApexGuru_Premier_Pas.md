# 🚀 ApexGuru - Guide Premier Pas

## Bienvenue dans ApexGuru v1.1.0 !

ApexGuru est votre assistant intelligent pour l'audit et la correction automatique de code Salesforce Apex. Ce guide vous accompagne pour vos premiers pas.

---

## 📋 Table des Matières

1. [🎯 Qu'est-ce qu'ApexGuru ?](#quest-ce-quapexguru)
2. [⚡ Démarrage Rapide](#démarrage-rapide)
3. [📊 Interface Principale](#interface-principale)
4. [🔍 Faire Votre Premier Audit](#faire-votre-premier-audit)
5. [🛡️ Système Anti-Hallucination](#système-anti-hallucination)
6. [📈 Comprendre les Résultats](#comprendre-les-résultats)
7. [🔧 Corrections Automatiques](#corrections-automatiques)
8. [💡 Conseils et Bonnes Pratiques](#conseils-et-bonnes-pratiques)

---

## 🎯 Qu'est-ce qu'ApexGuru ?

ApexGuru est un système d'audit de code Apex qui utilise l'intelligence artificielle locale pour :

- **🔍 Analyser** votre code Apex automatiquement
- **🛡️ Détecter** les vulnérabilités de sécurité (injections SOQL, etc.)
- **📊 Évaluer** la qualité et les performances
- **🔧 Proposer** des corrections automatiques sécurisées
- **📄 Générer** des rapports détaillés téléchargeables

### ✨ Fonctionnalités Principales

- **Multi-Agent** : Architecture avec agents spécialisés
- **Traitement Parallèle** : Optimisé pour les gros projets
- **IA Locale** : Aucune donnée envoyée vers l'extérieur
- **Anti-Hallucination** : Validation rigoureuse des suggestions d'IA
- **Corrections par Lot** : Application automatique des corrections
- **Interface Moderne** : Design intuitif style Streamlit

---

## ⚡ Démarrage Rapide

### Étape 1 : Accès à l'Application
1. Ouvrez votre navigateur
2. Allez sur `http://localhost:5000`
3. L'interface ApexGuru s'affiche automatiquement

### Étape 2 : Navigation
- **Sidebar gauche** : Menu de navigation principal
- **Page d'accueil** : Vue d'ensemble et métriques
- **Upload & Audit** : Pour télécharger et auditer votre code

### Étape 3 : Premier Test
1. Cliquez sur "Upload & Audit" dans le menu
2. Téléchargez un fichier ZIP contenant vos classes Apex
3. Lancez l'audit et observez les résultats !

---

## 📊 Interface Principale

### 🏠 Page d'Accueil
- **Tableau de bord** avec métriques temps réel
- **Statistiques** des derniers audits
- **Accès rapide** aux fonctionnalités principales

### 📋 Menu Navigation (Sidebar)
- **🏠 Accueil** : Dashboard principal
- **📤 Upload & Audit** : Upload de code et audit
- **📊 Monitoring** : Surveillance système
- **📚 Historique** : Historique des audits
- **🧠 Test RAG** : Test du système de recherche
- **📈 Métriques RAG** : Statistiques détaillées
- **⚙️ Configuration** : Paramètres système
- **📚 Guide d'Utilisation** : Documentation et aide

### 🎨 Interface Responsive
L'interface s'adapte automatiquement à votre écran (desktop, tablet, mobile).

---

## 🔍 Faire Votre Premier Audit

### Étape 1 : Préparation du Code
1. **Organisez vos fichiers Apex** dans un dossier
2. **Créez un ZIP** contenant :
   - Fichiers `.cls` (classes Apex)
   - Fichiers `.trigger` (triggers)
   - Sous-dossiers acceptés

### Étape 2 : Upload
1. Allez dans **"Upload & Audit"**
2. **Glissez-déposez** votre ZIP ou cliquez "Parcourir"
3. **Vérifiez** que le fichier est bien uploadé

### Étape 3 : Configuration Audit
**Options disponibles :**
- ✅ **Corrections automatiques** (recommandé)
- ✅ **Corrections par lot** (pour les gros projets)
- ✅ **Analyse de sécurité approfondie**
- ✅ **Génération de documentation**

### Étape 4 : Lancement
1. Cliquez **"Démarrer l'Audit"**
2. **Suivez la progression** en temps réel
3. **Patientez** pendant l'analyse (30s à 5min selon la taille)

### Étape 5 : Résultats
1. **Consultez le rapport** généré automatiquement
2. **Téléchargez le ZIP** avec les corrections
3. **Sauvegardez** pour référence future

---

## 🛡️ Système Anti-Hallucination

ApexGuru intègre un système de validation avancé pour éviter les suggestions d'IA dangereuses.

### 🔍 Validation en 5 Couches
1. **Syntaxe** : Vérification de la structure Apex
2. **Sémantique** : Cohérence des modifications
3. **Sécurité** : Détection de patterns dangereux
4. **Confiance** : Seuils stricts par type de correction
5. **Conformité** : Respect des bonnes pratiques Apex

### ⚠️ Seuils de Sécurité
- **Sécurité** : 85% minimum (très strict)
- **Code** : 75% minimum
- **Documentation** : 60% minimum

### 🚨 Détection Automatique
- **Injections SOQL** : `Database.query(...+...)`
- **Suppressions dangereuses** : `DELETE` non sécurisé  
- **Changements radicaux** : Modifications trop importantes
- **Confiance faible** : Suggestions incertaines

---

## 📈 Comprendre les Résultats

### 🎯 Types de Problèmes Détectés

#### 🔴 CRITIQUE (Priorité Maximale)
- **Injections SOQL** : Vulnérabilités de sécurité
- **Identifiants codés en dur** : Secrets exposés
- **Blocs catch vides** : Gestion d'erreurs manquante

#### 🟠 ÉLEVÉ
- **Requêtes dans boucles** : Problèmes de performance
- **DML dans boucles** : Limites governor

#### 🟡 MOYEN  
- **Boucles non optimisées** : Performance dégradée
- **Complexité élevée** : Maintenabilité

#### 🟢 FAIBLE
- **Documentation manquante** : Commentaires JavaDoc
- **Conventions de nommage** : Cohérence du code

### 📊 Métriques Qualité
- **Score global** : /100
- **Lignes de code** analysées
- **Complexité** cyclomatique
- **Ratio commentaires** : %
- **Index maintenabilité** : /100

### 📄 Rapport Détaillé
Chaque audit génère un rapport HTML avec :
- **Résumé exécutif** avec métriques clés
- **Liste détaillée** des problèmes par fichier
- **Suggestions de correction** avec exemples
- **Code avant/après** pour les corrections appliquées

---

## 🔧 Corrections Automatiques

### ⚡ Types de Corrections

#### 🛡️ Sécurité (Automatiques)
- **Injection SOQL** → Paramètres liés `:variable`
- **Requêtes dynamiques** → Requêtes statiques sécurisées

#### 📝 Documentation (Automatiques)
- **JavaDoc manquant** → Génération automatique
- **Commentaires inline** → Ajout contextuel

#### 🏃‍♂️ Performance (Semi-automatiques)
- **Boucles optimisées** → Enhanced for loops
- **Bulk processing** → Suggestions d'amélioration

### 🎛️ Options de Correction

#### 🔄 Corrections par Lot
- **Sélection multiple** : Choisissez les corrections à appliquer
- **Preview complet** : Visualisez tous les changements
- **Sauvegarde automatique** : Backup avant modification
- **Rollback disponible** : Annulation possible

#### 🛡️ Validation Intégrée
- **Vérification syntaxique** avant application
- **Détection de conflits** entre corrections
- **Résolution automatique** des overlaps
- **Rejet sécurisé** des suggestions dangereuses

### 📦 Téléchargement Résultats
Après audit, téléchargez un ZIP contenant :
- **Code original** (dossier `original/`)
- **Code corrigé** (dossier `corrected/`)  
- **Rapport HTML** détaillé
- **Logs d'audit** complets

---

## 💡 Conseils et Bonnes Pratiques

### 📁 Préparation du Code
- **Structure claire** : Organisez vos fichiers par fonction
- **Noms explicites** : Classes et méthodes bien nommées
- **Taille raisonnable** : Maximum 50MB par ZIP
- **Encodage UTF-8** : Évite les problèmes de caractères

### 🔍 Utilisation Optimale
- **Corrections par lot** pour > 10 fichiers
- **Audit régulier** : Intégrez dans votre workflow
- **Review manuelle** : Vérifiez les corrections critiques
- **Sauvegarde système** : Gardez vos originaux

### ⚡ Performance
- **Fichiers volumineux** : Privilégiez l'audit par lots
- **Réseau stable** : Upload peut prendre du temps
- **RAM disponible** : Fermez applications inutiles

### 🛡️ Sécurité
- **Données sensibles** : ApexGuru fonctionne en local
- **Aucun envoi externe** : Vos données restent privées
- **Validation stricte** : Les garde-fous sont très conservateurs

### 📊 Interprétation
- **Score < 70** : Code nécessite attention
- **Score 70-85** : Qualité correcte avec améliorations
- **Score > 85** : Excellente qualité
- **Critiques = 0** : Objectif sécurité atteint

---

## 🔧 Résolution des Problèmes Courants

### ❌ "Fichier ZIP invalide"
- **Vérifiez** que le ZIP contient des fichiers `.cls` ou `.trigger`
- **Réduisez la taille** si > 50MB
- **Recompressez** avec un outil standard

### ⏳ "Audit très lent"
- **Réduisez** le nombre de fichiers
- **Fermez** autres applications consommatrices
- **Redémarrez** ApexGuru si nécessaire

### 🚫 "Aucune correction proposée"
- **Normal** si code déjà de bonne qualité
- **Vérifiez** les options d'audit activées
- **Consultez** les métriques qualité

### 📄 "Rapport illisible"
- **Téléchargez** le ZIP complet
- **Ouvrez** le fichier HTML avec un navigateur moderne
- **Vérifiez** l'encodage UTF-8

---

## 🆘 Support et Ressources

### 🔗 Liens Utiles
- **Interface Web** : `http://localhost:5000`
- **Guide d'Utilisation** : `/premier_pas`
- **Métriques Système** : `/monitoring`

### 📞 Aide Rapide
Si vous rencontrez des difficultés :
1. **Consultez** la page `/monitoring` pour l'état système
2. **Testez** avec un petit fichier d'abord
3. **Vérifiez** les logs dans la console
4. **Redémarrez** l'application si nécessaire

### 🎯 Prochaines Étapes
Une fois familiarisé avec ApexGuru :
- **Intégrez** dans votre workflow de développement
- **Explorez** les fonctionnalités avancées
- **Personnalisez** les règles d'audit
- **Automatisez** avec des scripts

---

## ✨ Conclusion

**Félicitations !** Vous êtes maintenant prêt à utiliser ApexGuru efficacement.

### 🎉 Points Clés à Retenir
- **Sécurité d'abord** : Les erreurs critiques sont prioritaires
- **Validation IA** : Système anti-hallucination très strict
- **Corrections sûres** : Toujours avec backup automatique
- **Audit régulier** : Intégrez dans votre routine de développement

### 🚀 Bon Audit !

ApexGuru vous accompagne pour un code Apex plus sûr, plus performant et mieux documenté !

---

*ApexGuru v1.1.0 - Système d'audit intelligent pour Salesforce Apex*  
*Guide créé le : $(date)*  
*Pour plus d'informations : Consultez l'interface web*