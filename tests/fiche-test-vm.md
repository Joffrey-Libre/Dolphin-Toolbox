# Fiche de test manuel (une VM = une copie de cette fiche)

VM : ………………………  Système/version : ………………………  Session (Wayland/X11) : ………

## 0. Avant
- [ ] `bash tests/test-vm.sh` lancé, `rapport-vm.txt` à envoyer

## 1. Installation
- [ ] `./install.sh` démarre, l'assistant s'ouvre, le numéro de version est dans la barre de titre
- [ ] Les paquets manquants sont proposés/installés sans erreur (noter lesquels échouent)
- [ ] Fin d'installation affichée correctement

## 2. Menus Dolphin
- [ ] Clic droit sur un PDF : les entrées de la Boîte à outils apparaissent (après redémarrage de Dolphin si besoin)
- [ ] Clic droit sur une image : conversion en PDF
- [ ] Une action simple (ex. compresser un PDF) va jusqu'au bout

## 3. Éditeur PDF
- [ ] Ouverture d'un PDF, miniatures visibles, réorganisation / suppression d'une page
- [ ] Visionneuse : zoom + / − (boutons, Ctrl+molette, Ctrl + / Ctrl −), Ctrl+0 ajuste
- [ ] Texte ajouté sur une page, police lisible
- [ ] Enregistrer, rouvrir le fichier : le résultat est correct

## 4. Formulaire
- [ ] Ouverture d'un formulaire (cerfa), zoom au clavier, remplissage d'un champ
- [ ] Profils : création, menu au clic en mode texte, « ✎ Écrire moi-même » en haut
- [ ] Protection par mot de passe (création, verrouillage, déverrouillage)

## 5. Fermeture
- [ ] Fermer par la croix et par le clic droit de la barre des tâches : message de confirmation, pas d'erreur
- [ ] Aucun fichier `~/.cache/dolphin-scripts/editeur-pdf-erreurs.log` créé (sinon me l'envoyer)

## Remarques (ce qui ne va pas, captures d'écran bienvenues)
