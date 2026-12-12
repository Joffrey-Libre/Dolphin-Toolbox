# Sécurité / Security

Français d'abord, English below.

## Signaler une faille

Si vous trouvez un problème de sécurité, merci de ne pas le publier tout de suite : utilisez l'onglet **Security → Report a vulnerability** du dépôt GitHub (signalement privé). À défaut, ouvrez un ticket en écrivant seulement « problème de sécurité, merci de me contacter », sans les détails. Les corrections de sécurité passent avant le reste.

## Ce que fait le logiciel avec les droits administrateur

- **Seuls l'installeur, l'outil « Droits d'accès (administrateur) » et le formatage de clé USB demandent des droits administrateur.** L'éditeur PDF et les autres menus Dolphin n'en demandent jamais.
- **Le mot de passe n'est jamais vu par le logiciel.** L'autorisation est demandée par le système lui-même (`pkexec` / polkit), dans sa propre fenêtre. Seule exception : si `pkexec` ou sa fenêtre d'autorisation manque, l'installeur retombe sur l'ancienne méthode (saisie du mot de passe, puis `sudo` ou `su`). Le mot de passe reste alors en mémoire le temps de l'opération, n'est écrit ni dans un fichier ni dans un journal, et n'est jamais passé sur une ligne de commande.
- **Un petit broker (`scripts/root_broker.py`) est lancé une seule fois avec les droits root** pendant l'installation. Il écoute sur un socket Unix privé (dossier en 700, fichier en 600), n'accepte que le même utilisateur (SO_PEERCRED), et s'arrête dès que l'installeur se ferme. Tant qu'il tourne, un programme lancé sous votre compte pourrait lui demander une commande : c'est l'équivalent d'un `sudo` resté ouvert, limité à la durée de l'installation.
- **Ce qui est exécuté en root** : installation ou retrait de paquets de la distribution (`dnf`, `apt`, `urpmi`…), copie des fichiers de menu et de l'imprimante virtuelle (CUPS), et, si vous choisissez l'assistant IA, le script d'installation officiel d'Ollama (`ollama.com`). Sur les distributions avec AppArmor, une règle locale autorise le programme d'impression PDF à lancer notre script de notification (`/usr/local/bin/cups-pdf-notify.sh`) hors de son confinement ; la règle est retirée à la désinstallation.
- **Formatage de clé USB** : seuls les périphériques USB et cartes mémoire sont proposés, et la taille et le modèle sont revérifiés juste avant d'écrire.

## Ce que le logiciel envoie sur le réseau

- **Une vérification des mises à jour par semaine** (interrogation anonyme de `api.github.com`). Rien d'autre n'est envoyé : pas de statistiques, pas d'identifiant.
- **Le rapport de problème** n'est envoyé que si vous cliquez vous-même : le contenu est visible avant l'envoi, et les chemins, noms de fichiers, adresses et noms de machine sont masqués.
- **L'assistant IA** parle uniquement à Ollama sur votre ordinateur (`127.0.0.1`).

## Mises à jour

La mise à jour télécharge la version publiée sur GitHub et la compare à son **empreinte SHA-256**, publiée à côté du zip (depuis la 0.13.204). Si elles diffèrent, ou si l'empreinte est introuvable ou illisible, rien n'est installé (obligatoire depuis la 0.13.211 : plus de repli sur une archive non vérifiable). L'empreinte protège d'un fichier abîmé ou remplacé en route ; elle ne remplace pas une signature (non encore en place).

## Vérifications

Les scripts shell passent `shellcheck` sans avertissement. Le dépôt contient une suite de tests automatiques (`tests/auto`) lancée avant chaque version. Le code est sous licence GPL-3.0 : vous êtes invité à le lire.

## Améliorations prévues

La sécurité est une priorité du projet, et plusieurs durcissements sont prévus dans les versions suivantes, sans date annoncée :

- **signer les versions** (signature GPG), pour que la mise à jour vérifie une vraie signature et pas seulement une empreinte ;
- **restreindre le broker d'administration** aux seules commandes dont l'installeur a besoin ;
- **resserrer la règle AppArmor** du programme d'impression, aujourd'hui large ;
- **limiter encore ce que l'installeur fait en administrateur**, au fur et à mesure des retours des utilisateurs de chaque distribution.

Vos retours, surtout ceux des utilisateurs de Debian, Ubuntu et Mageia, comptent beaucoup pour décider des priorités.

---

## Reporting a vulnerability

If you find a security problem, please do not publish it right away: use **Security → Report a vulnerability** on the GitHub repository (private report). Otherwise open an issue saying only “security problem, please contact me”, without details. Security fixes come first.

## What the software does with administrator rights

- **Only the installer, the “Permissions (administrator)” tool and the USB-stick formatter ask for administrator rights.** The PDF editor and the other Dolphin menus never do.
- **The password is never seen by the software.** The authorization is requested by the system itself (`pkexec` / polkit) in its own window. The only exception: if `pkexec` or its authorization window is missing, the installer falls back to the old method (password typed, then `sudo` or `su`). The password then stays in memory for the duration of the operation, is never written to a file or a log, and is never passed on a command line.
- **A small broker (`scripts/root_broker.py`) is started once with root rights** during the installation. It listens on a private Unix socket (folder 700, file 600), only accepts the same user (SO_PEERCRED), and stops as soon as the installer closes. While it runs, a program started under your account could ask it to run a command: this is the equivalent of an open `sudo`, limited to the installation.
- **What runs as root**: installing or removing distribution packages (`dnf`, `apt`, `urpmi`…), copying the menu files and the virtual printer (CUPS), and, if you choose the AI assistant, Ollama's official install script (`ollama.com`). On distributions with AppArmor, a local rule lets the PDF printing program run our notification script (`/usr/local/bin/cups-pdf-notify.sh`) outside its confinement; the rule is removed on uninstall.
- **USB-stick formatting**: only USB devices and memory cards are offered, and the size and model are checked again right before writing.

## What the software sends over the network

- **One update check per week** (anonymous query to `api.github.com`). Nothing else is sent: no statistics, no identifier.
- **The problem report** is only sent if you click yourself: the content is visible before sending, and paths, file names, addresses and host names are masked.
- **The AI assistant** only talks to Ollama on your own computer (`127.0.0.1`).

## Updates

The update downloads the version published on GitHub and compares it with its **SHA-256 checksum**, published next to the zip (since 0.13.204). If they differ, or if the checksum is missing or unreadable, nothing is installed (mandatory since 0.13.211: no more fallback to an unverifiable archive). The checksum protects against a damaged or swapped file in transit; it does not replace a signature (not yet in place).

## Checks

The shell scripts pass `shellcheck` without warnings. The repository contains an automated test suite (`tests/auto`) run before every version. The code is under the GPL-3.0 licence: you are welcome to read it.

## Planned improvements

Security is a priority of the project, and several hardening steps are planned for later versions, with no announced date:

- **sign the releases** (GPG signature), so that the update checks a real signature and not only a checksum;
- **restrict the administration broker** to the commands the installer really needs;
- **narrow the AppArmor rule** of the printing program, which is broad today;
- **further limit what the installer does as administrator**, as feedback comes in from the users of each distribution.

Your feedback, especially from Debian, Ubuntu and Mageia users, matters a lot in deciding priorities.
