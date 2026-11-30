# Écoute & Lis — V16

Prototype de liseuse pédagogique inclusive et multilingue.

- Interface V16 validée lors des essais locaux : traduction au survol et synchronisation de la lecture vocale.
- Serveur V14/V15 inchangé : NLLB-200, CTranslate2 INT8, onze langues d’appui.
- Importation PDF, Word, TXT et images ; personnalisation typographique et visuelle ; voix locales fr-FR.

## Démarrage local sur Mac

Python 3.10 à 3.13 requis. Dans le dossier du projet :

```sh
bash Lancer.command
```

Ouvrir `http://127.0.0.1:8765/`. Contrôler le moteur avec `curl -sS http://127.0.0.1:8765/health`. Le premier démarrage installe les dépendances, télécharge et convertit le modèle si nécessaire. Pour une installation existante, conserver le dossier et le cache du modèle.

## Publication et accès des élèves

GitHub héberge le code. GitHub Pages ne peut pas exécuter le serveur Python de traduction. La version actuelle écoute uniquement sur 127.0.0.1 et ne doit pas être exposée directement à Internet. Pour un accès partagé, prévoir un hébergement institutionnel ou un service Python autorisé, avec HTTPS, contrôle d’accès, limitation des requêtes et validation institutionnelle de la confidentialité. Générer le QR code à partir de l’URL effective de l’application après validation de la traduction en ligne.

## Limites

Prototype expérimental. Les traductions peuvent être erronées, en particulier le vocabulaire disciplinaire. Les onze langues ne sont pas toutes validées linguistiquement. Le modèle NLLB-200 distilled 600M est sous licence CC-BY-NC 4.0 et sa fiche précise qu’il n’est pas destiné à la production : https://huggingface.co/facebook/nllb-200-distilled-600M. Les documents ne sont pas volontairement conservés par le serveur de traduction ; les bibliothèques PDF et OCR peuvent nécessiter des téléchargements externes. Aucun poids de modèle, environnement Python ni document d’élève inclus dans ce dépôt.
