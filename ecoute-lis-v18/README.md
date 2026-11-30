# Écoute & Lis — V21 classe — mots

Prototype pour l'essai en classe du 1er décembre 2026. Interface V21 lexicale, issue de V20, moteur V16 conservé. Chrome traduit sur l'appareil lorsqu'il le peut ; sinon, le relais utilise le moteur INT8 existant du Mac. Aucun appel Google Cloud, aucune clé, aucun abonnement. Le relais utilise uniquement Python standard. Le dossier V16 et son environnement ne sont pas modifiés.

## Essai sur le Mac

1. Garder V16 active sur 127.0.0.1:8765. Dans un autre Terminal, contrôler `curl -sS http://127.0.0.1:8765/health`. L'état doit être `ready` et les langues présentes. Sinon démarrer `cd ~/Downloads/ecoute-lis-v11 && bash Lancer.command` dans un Terminal dédié.
2. Décompresser la mise à jour V21 sur l’installation classe existante. Si V18 tourne déjà, elle servira le nouveau fichier index.html après actualisation forcée dans Chrome (⌘ + Maj + R) : ne pas lancer une seconde instance sur 8767. Sinon : Dans un nouveau Terminal : `cd ~/Downloads/ecoute-lis-v18 && bash Lancer.command`.
3. Ouvrir Chrome : `open -a "Google Chrome" http://127.0.0.1:8767/`.
4. Sélectionner pachto, géorgien, bosniaque ou serbe : si Chrome indique la langue indisponible, INT8 s'active automatiquement lorsque V16 est prête. Survoler un mot puis traduire une phrase. Pour les autres langues cliquer « Activer la traduction » si Chrome doit être préparé ; le menu de traduction permet aussi de choisir INT8. Tester le surlignage séparément. V17 (port 8766) peut être arrêtée ou conservée.

## Essai sur les postes des élèves (réseau local autorisé uniquement)

Le mode réseau est facultatif. Demander l'accord du responsable du réseau, et utiliser seulement des textes d'exemple non personnels et non confidentiels. Le Mac et les postes doivent pouvoir communiquer sur le même réseau privé. Ne jamais modifier les pare-feu, ouvrir un port sur le routeur ni exposer ce serveur à Internet. Le réseau scolaire peut empêcher les échanges entre appareils : dans ce cas, utiliser le Mac en atelier accompagné ou un hébergement institutionnel. Sur HTTP en réseau local, Chrome natif peut être indisponible (contexte non sécurisé) ; INT8 assurera alors toutes les traductions. Le serveur est expérimental, non chiffré, avec concurrence limitée ; il ne remplace pas un service institutionnel sécurisé.

Arrêter seulement la passerelle classe (V18/V19/V20/V21) (Ctrl+C). Sur le Mac, relever l'adresse IPv4 privée de l'interface Wi-Fi (`ipconfig getifaddr en0`, ou Réglages système > Réseau > Wi-Fi > Détails > TCP/IP). Puis lancer :

```
cd ~/Downloads/ecoute-lis-v18
bash Lancer.command --classe ADRESSE_IP_PRIVEE
```

Remplacer ADRESSE_IP_PRIVEE par l'adresse réelle. Le Terminal affiche une URL HTTP avec un jeton aléatoire valable pour cette exécution. Le lien est réservé aux participants autorisés. Ouvrir cette URL sur un poste élève et vérifier la traduction avant de la diffuser. Créer le QR code via la fonction de partage de Chrome (Créer un code QR) à partir de cette URL exacte ; il change si le serveur est relancé. Ne pas utiliser 127.0.0.1 ni le QR GitHub. Garder le Mac et les deux serveurs actifs pendant la séance. Arrêter la passerelle après la séance. Aucun document ni texte n'est écrit sur disque par ce relais ; le moteur V16 peut garder un cache en mémoire. Les modules d'import PDF/OCR peuvent télécharger des fichiers externes.

## Validation

`python3 test_v18.py` : test HTTP avec serveur V16 simulé, onze codes de langue, rejet des requêtes invalides et origines étrangères, contrôle du lien réservé, indisponibilité du moteur. `test_browser.py` : test Playwright facultatif, réponses simulées. La qualité linguistique, la charge de plusieurs élèves, les voix disponibles et la compatibilité des postes du lycée restent à vérifier. Les poids NLLB-200 sont sous licence CC-BY-NC 4.0 ; le modèle est destiné à la recherche, pas à une mise en production. Ce mode est un prototype d'essai, pas une application publique.

## V21 : aide lexicale courte

Au survol (ou appui long tactile) : seule la traduction du mot est demandée. Quelques règles ciblées en français distinguent notamment « lit » (lire) dans « Lina lit la consigne », « entre » (entrer) dans « Elle entre dans la salle », « porte » (porter) dans « Il porte un sac », et les noms « le lit » et « la porte ». Les formes courantes de « souligner » et « distribuer » peuvent être traduites à l’infinitif. Ces règles ne constituent pas une analyse grammaticale complète ; les traductions restent indicatives et peuvent être ambiguës. Aucun passage entier n’est affiché au survol. Une réponse lexicale trop longue est remplacée par « À vérifier ». La phrase, la sélection ou le document sont traduits uniquement via les commandes explicites. Les moteurs, le port et les réglages restent inchangés.

Installation : décompresser l’archive dans Téléchargements, actualiser la page http://127.0.0.1:8767/ (Cmd+Maj+R). Le dossier ecoute-lis-v18 et les serveurs V16 et V18 existants sont réutilisés. Ne pas arrêter les serveurs pour cette mise à jour.

Tests : `node test_mots.js` vérifie les règles lexicales, la limitation du résultat et le chemin de survol avec traduction simulée. La qualité des traductions réelles dans les onze langues n’est pas validée par ces tests.
