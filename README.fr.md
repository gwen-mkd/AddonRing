<p align="center"><img src="docs/images/logo.png" width="240" alt="AddonRing logo"></p>

<h1 align="center">AddonRing</h1>

<p align="center">for Blender<br><b><i>Un plugin pour les gouverner tous.</i></b></p>

<p align="center"><a href="README.md">English</a> · <b>Français</b></p>

**Ne perdez plus des heures à chaque mise à jour de Blender ou d'un plugin.**
AddonRing garde vos plugins et Blender lui-même à jour depuis un seul panneau,
dans Blender. Plus vous avez de plugins, plus vous gagnez de temps.

**Il fonctionne avec [Superhive](https://superhivemarket.com)** (anciennement Blender
Market), la boutique de plugins pour Blender : connectez votre compte, et vos achats
viennent à vous. **Il marche aussi sans compte**, avec les plugins que vous
téléchargez vous-même.

**Il met aussi Blender lui-même à jour, en quelques clics, uniquement si Blender est
[portable](#pourquoi-un-blender-portable-)**, sous Linux. Si Blender a été installé par votre système
(logithèque, Snap, Flatpak), par Steam ou par le Microsoft Store, AddonRing peut toujours gérer vos plugins,
mais ses deux boutons refusent de mettre Blender à jour : faites-le là où vous l'avez installé.

![Le panneau AddonRing](docs/images/panel.png)

*L'interface du plugin est en anglais ; les noms des boutons sont donc donnés en
anglais.*

## Pourquoi un Blender portable ?

AddonRing est fait pour un Blender **portable** ; voici donc d'abord le principe.

**Un Blender normal** est à deux endroits : le programme d'un côté, et de l'autre vos plugins
et vos réglages, dans un dossier caché de votre système.

**Un Blender portable** est un seul dossier avec tout dedans : le programme, vos plugins et vos
réglages. Rien n'est installé dans votre système : vous ouvrez le dossier et vous lancez
Blender. C'est le même Blender, avec les mêmes fonctions ; seul change l'endroit où il range
ses affaires.

```
Blender normal                     Blender portable
  le programme     -> quelque part   blender-5.3/
  vos plugins      -> dossier caché    ├── le programme
  vos réglages     -> dossier caché    └── portable/  <- vos plugins et vos réglages
```

Pour en faire un, il suffit de créer un dossier vide nommé `portable` dans le dossier de
Blender.

### Avantages

- Tout est dans un seul dossier : le programme, vos plugins, vos réglages. Pour sauvegarder ou
  déplacer tout votre Blender, copiez ce dossier.
- Plusieurs Blender peuvent vivre côte à côte sans mélanger leurs réglages : vous pouvez
  essayer un nouveau Blender et garder l'ancien pour vos projets en cours.
- Rien n'est éparpillé dans votre système : pour retirer un Blender, supprimez son dossier.

### Inconvénients

- Votre système ne le met pas à jour pour vous.
- Aucune icône n'est ajoutée au menu de vos applications.
- Chaque version prend sa propre place sur le disque, avec sa propre copie des plugins.
- Une nouvelle version démarre vide : c'est à vous d'y remettre vos plugins et vos réglages.
- Le dossier contient vos réglages privés, dont votre clé Superhive : ne le partagez jamais.

### Le gros avantage avec AddonRing

Il fait la partie pénible à votre place :

- **Pour une petite mise à jour** (5.3.1 vers 5.3.2), il remplace Blender dans le même
  dossier, après avoir fait une sauvegarde. Vos plugins et vos réglages ne bougent pas.
- **Pour une nouvelle version** (5.3 vers 5.4), il crée **un nouveau dossier** et y copie tous
  vos plugins et vos réglages. Il crée aussi le lanceur, avec l'icône que vous avez choisie.
  Votre **ancien Blender reste intact** dans son dossier : si un plugin ne marche plus, ouvrez
  l'ancien et continuez à travailler.

Cette différence est très importante : voir
[Mises à jour mineures et majeures](#mises-à-jour-mineures-et-majeures).

Ce qui reste à votre charge : ajouter le lanceur à votre menu (une ligne à copier, donnée plus
bas), la place sur le disque, et supprimer les vieux Blender dont vous n'avez plus besoin.

**Prêt ?** Chaque geste est expliqué à l'étape [1. Rendre Blender portable](#1-rendre-blender-portable).

## Mises à jour mineures et majeures

AddonRing affiche deux sortes de mises à jour de Blender, **Minor** (mineure) et **Major**
(majeure), et ne les traite pas de la même façon. Regardez quel chiffre change :

| | Mineure (Minor) | Majeure (Major) |
|---|---|---|
| **Ce qui change** | Le **dernier** chiffre | Le chiffre du **milieu** (ou le premier) |
| **Exemples** | 4.1.1 vers 4.1.2, 5.3.1 vers 5.3.2 | 4.3 vers 4.4, 5.3 vers 5.4 |
| **Ce que Blender apporte** | Surtout des corrections de bugs | Des nouveautés, et des changements dans Blender |
| **Risque pour vos plugins** | Faible | **Plus élevé : certains plugins peuvent ne plus marcher** |
| **Ce que fait AddonRing** | Il fait une sauvegarde, puis remplace Blender **dans le même dossier** | Il crée **un nouveau dossier** à côté de l'ancien, et y copie vos plugins et vos réglages |
| **Votre ancien Blender** | Gardé dans une archive de sauvegarde | **Gardé tel quel, prêt à servir** |

**« Majeure » est seulement notre mot pour les distinguer.** Passer de la 4.3 à la 4.4 n'est
pas une vraie version majeure de Blender : une vraie, c'est passer de Blender 3 à Blender 4.
Mais les plugins peuvent déjà casser entre la 4.3 et la 4.4. AddonRing prend donc les mêmes
précautions : un nouveau dossier, et l'ancien Blender est gardé. Pour une vraie version majeure
(de la 5 à la 6, par exemple), il fait la même chose.

*(Les numéros en 4.x servent seulement à expliquer : AddonRing demande Blender 5.2 LTS ou
plus récent.)*

**La mise à jour mineure, pas à pas.** AddonRing télécharge la nouvelle version, la vérifie,
et enregistre l'actuelle dans une archive du dossier `old`. Quand vous fermez Blender, le
programme est remplacé et se rouvre. Si la nouvelle version ne démarre pas, l'ancienne est
remise en place.

- L'archive contient **le programme et vos préférences de Blender**.
- Elle ne contient **pas** vos plugins : ils restent à leur place, dans `portable`, qui n'est
  pas touché.
- Pour revenir en arrière plus tard, extrayez l'archive à la main. Quand tout marche bien, vous
  pouvez la supprimer.

**La mise à jour majeure, pas à pas.** AddonRing crée `blender-5.4` à côté de `blender-5.3`,
y copie tout votre dossier `portable`, et crée le lanceur. Rien ne change dans `blender-5.3`.

- Ouvrez le nouveau et regardez la liste : les plugins qui n'acceptent pas cette version sont en
  **rouge**. Un plugin qui n'est pas en rouge peut quand même avoir un problème : testez ceux
  dont vous avez besoin.
- Tant qu'un plugin important ne marche pas, continuez à travailler dans l'ancien Blender.
- Ensuite, les deux sont séparés : un plugin ou un réglage changé dans l'un ne change pas dans
  l'autre.
- Quand vous n'avez plus besoin de l'ancien, supprimez son dossier vous-même. AddonRing ne le
  fait jamais.

## Est-il fait pour vous ?

**Oui**, si vous utilisez Blender sous Linux avec beaucoup de plugins, achetés sur
Superhive ou téléchargés ailleurs. Au-delà d'une dizaine de plugins régulièrement mis à
jour, il vaut vraiment le coup : c'est là que tout faire à la main prend du temps.

**Non**, si vous n'utilisez aucun plugin, ou seulement deux ou trois que vous mettez à
jour de temps en temps : le faire à la main va assez vite. Non plus si vous êtes sous Windows ou macOS sans
vouloir l'adapter vous-même (il n'est testé que sous Linux), ou si vous avez besoin
d'assistance : il est [fourni tel quel](#à-lire-dabord--fourni-tel-quel).

## Deux façons de l'utiliser

| | Avec un compte Superhive | Sans compte |
|---|---|---|
| **Comment** | Collez une fois votre [clé API](#3-obtenir-votre-clé-api-superhive), puis cliquez sur **Refresh** | Déposez dans votre dossier `hub` les `.zip` de plugins téléchargés, de n'importe quelle boutique ou site : ils apparaissent au prochain démarrage de Blender, ou tout de suite avec **Refresh** |
| **Nouvelles versions** | **Refresh** les trouve | Vous les téléchargez vous-même et les déposez dans le hub |
| **Comparer, installer, mettre à jour, revenir à une ancienne version** | Oui | Oui |
| **Mettre Blender à jour avec vos plugins** | Oui | Oui |

Les deux peuvent se combiner. Voir [Ajouter des plugins à la main](#ajouter-des-plugins-à-la-main).

## Pourquoi AddonRing ?

**Sans lui**, chaque nouveau Blender ramène les mêmes corvées : le télécharger, le
régler, réinstaller ses plugins un par un, retourner sur la boutique chercher le
bon fichier, vérifier ceux qui marchent encore, et espérer n'avoir rien oublié.
Puis tout recommencer à la version suivante.

**Avec lui**, ce travail se fait en quelques clics :

- **Tout voir d'un coup d'œil.** Une seule liste montre chaque plugin, sa version
  installée, la meilleure version que vous possédez pour ce Blender, et une
  couleur : à jour, mise à jour disponible, incompatible.
- **Passer à un nouveau Blender avec tout en place.** Une nouvelle version (5.3 vers 5.4) s'installe
  à côté de l'actuelle, avec une copie de vos plugins et de vos préférences. Votre
  Blender actuel n'est pas touché : vous pouvez toujours y revenir.
- **Mettre Blender à jour en un clic.** Le téléchargement, la vérification, la
  sauvegarde et le remplacement se font pour vous ; l'ancienne version revient si
  la nouvelle ne démarre pas.
- **Installer la bonne version d'un plugin**, ou revenir à une plus ancienne, sans
  fouiller vos téléchargements : toutes les versions restent dans votre propre
  bibliothèque, le *hub*.
- **Récupérer vos achats Superhive sans passer par le site.** AddonRing liste
  ce que vous possédez et télécharge seulement ce que vous choisissez. *(Il faut un compte
  Superhive ; tout le reste marche sans.)*
- **Essayer un plugin que son auteur n'a pas encore mis à jour**, et revenir en
  arrière en un clic.

Rien n'est téléchargé, installé ou remplacé sans votre confirmation.

## À lire d'abord : fourni tel quel

- **Ce plugin a été codé avec une IA**. Les idées, les choix et les essais dans
  Blender viennent de l'auteur ; le code a été écrit par l'IA.
- **Testé sous Linux seulement.** Sous Windows et macOS, vous l'utilisez à vos
  risques : le mieux est de créer votre propre **fork** et de l'adapter à votre
  système.
- **Ni maintenance ni support.** C'est un plugin personnel, partagé tel qu'il est.
  Les issues et les demandes de fonctions ne sont pas traitées.
- **Vos commentaires sont les bienvenus** dans l'onglet [**Discussions**](https://github.com/gwen-mkd/AddonRing/discussions) de la page GitHub, sans
  promesse de réponse ni d'aide.
- **Envie de participer**, ou de le faire marcher sous Windows ou macOS ? Voyez
  [Contribuer ou reprendre le projet](#contribuer-ou-reprendre-le-projet).
- **Envie de changer ou d'ajouter quelque chose ? Faites un fork.** La licence
  (GPL-3.0 ou ultérieure) le permet : une version que vous partagez doit garder la
  même licence.
- **Aucune garantie**, comme l'indique la [licence](LICENSE). Gardez vos propres
  sauvegardes.
- **C'est Blender qui installe les plugins, pas AddonRing.** Voyez
  [Un plugin ne marche pas](#un-plugin-ne-marche-pas).

<img src="docs/images/logo-small.png" width="22" alt=""> **Sommaire :** [Ce qu'il faut](#ce-quil-faut) ·
[Quelques mots](#quelques-mots-avant-de-commencer) ·
[**Pourquoi un Blender portable ?**](#pourquoi-un-blender-portable-) ·
[**Mises à jour mineures et majeures**](#mises-à-jour-mineures-et-majeures) ·
[1. Blender portable](#1-rendre-blender-portable) ·
[2. Installer AddonRing](#2-installer-addonring) ·
[3. Clé API Superhive](#3-obtenir-votre-clé-api-superhive) ·
[4. Au quotidien](#4-au-quotidien) · [Réglages](#réglages) ·
[Problèmes](#problèmes) · [Contribuer](#contribuer-ou-reprendre-le-projet) ·
[Détails](#détails)

## Ce qu'il faut

- Blender 5.2 LTS ou plus récent. Testé sur la 5.2.6 et la 5.3.1.
- Un compte Superhive, seulement pour télécharger vos achats.
- **Linux** et un Blender **portable** (étape 1) pour les deux boutons de mise à
  jour de Blender. Ils ne marchent pas sous Windows et macOS, et le reste n'y est
  pas testé.

## Quelques mots avant de commencer

Vous n'avez pas besoin de bien connaître Blender pour suivre ce guide. Si vous êtes
bloqué, vous pouvez aussi donner cette page entière à une IA et lui demander de vous
guider : toutes les étapes y sont écrites. Ne lui donnez jamais votre clé API.

Ces mots reviennent souvent :

| Mot | Ce que c'est |
|---|---|
| **Plugin** (ou *add-on*, *extension*) | Un petit programme qui ajoute des fonctions à Blender. On le télécharge en général sous forme de fichier `.zip`. |
| **Hub** | Un simple dossier de votre ordinateur, où AddonRing garde les `.zip` de vos plugins. |
| **Panneau** | La fenêtre d'AddonRing dans Blender, avec tous ses boutons. |
| **Préférences** | La fenêtre des réglages de Blender : menu **Edit**, en haut à gauche, puis **Preferences...** |
| **Mise à jour mineure** | Seul le dernier chiffre change : 5.3.1 vers 5.3.2. |
| **Mise à jour majeure** | Le chiffre du milieu change : 5.3 vers 5.4. [En savoir plus](#mises-à-jour-mineures-et-majeures). |
| **Lanceur** | L'icône sur laquelle on clique pour ouvrir un programme. |

Si votre Blender est en français, certains menus portent un nom français (**Edit** devient
**Édition**, par exemple). Les boutons d'AddonRing restent en anglais.

## 1. Rendre Blender portable

Le principe est expliqué dans [Pourquoi un Blender portable ?](#pourquoi-un-blender-portable-)

Il suffit d'**un dossier vide nommé `portable`, dans le dossier de Blender**.

**Télécharger Blender**

1. Allez sur <https://www.blender.org/download/> et téléchargez la version **Linux**.
   Vous obtenez un fichier dont le nom finit par `.tar.xz`, en général dans votre dossier
   de téléchargements. N'installez pas Blender depuis la logithèque de votre système :
   cette version ne peut pas être rendue portable de cette façon.

**Le mettre à l'endroit où vous voulez le garder**

2. Dans votre dossier personnel, créez un dossier nommé `Blender` : clic droit dans une
   zone vide, puis **Nouveau dossier** (ou *Créer un dossier*).
3. Revenez au fichier téléchargé, faites un clic droit dessus et choisissez **Extraire
   ici**. Vous obtenez un dossier au nom assez long, comme `blender-5.3.1-linux-x64`.
4. Déplacez ce dossier dans votre dossier `Blender` : couper-coller, ou glisser avec la
   souris.
5. Renommez-le `blender-5.3` (clic droit, **Renommer**). C'est plus court, et AddonRing
   nomme les versions suivantes de la même façon.

**Créer le dossier `portable`**

6. Ouvrez le dossier `blender-5.3`. Vous voyez beaucoup de fichiers, dont un nommé
   `blender` : vous êtes au bon endroit.
7. Ici même, à côté du fichier `blender`, créez un nouveau dossier et nommez-le exactement
   `portable` : tout en minuscules, sans espace. Laissez-le vide.

Vous devez avoir ceci :

```
Blender/                   <- le dossier créé à l'étape 2
└── blender-5.3/           <- le dossier de Blender
    ├── blender            <- le programme
    ├── blender-launcher   <- le fichier à double-cliquer
    ├── portable/          <- le dossier vide que vous venez de créer
    └── ... beaucoup d'autres fichiers, n'y touchez pas
```

Le dossier ressemble maintenant à ceci : **1** est le dossier que vous venez de créer, **2** le
fichier qui ouvre Blender (vos icônes peuvent être différentes).

![Le dossier de Blender avec le dossier portable](docs/images/portable-folder.png)

**Ouvrir Blender**

8. Double-cliquez sur `blender-launcher`. Si une fenêtre demande quoi faire, choisissez
   **Lancer** (ou *Exécuter*).
9. Vérifiez que tout marche : dans Blender, ouvrez les préférences en cliquant sur **Edit** en
   haut à gauche (**1**), puis sur **Preferences...** (**2**).

![Le menu Edit, puis Preferences](docs/images/edit-menu.png)

10. Dans cette fenêtre, cliquez sur
   **Save Preferences** en bas à gauche (dans le menu à trois traits si vous ne le voyez
   pas), puis regardez dans le dossier `portable` : il n'est plus vide.

> **Vous utilisez déjà Blender et voulez garder vos réglages et vos plugins ?** Créez
> `portable` comme ci-dessus, mais avant d'ouvrir Blender, copiez-y vos anciens réglages.
> Ils sont dans un dossier caché de votre dossier personnel : appuyez sur **Ctrl+H** dans
> le gestionnaire de fichiers pour voir les fichiers cachés, puis ouvrez `.config`,
> `blender` et le numéro de votre version (`5.3`). Copiez **ce qu'il y a dedans** et
> collez-le dans `portable`. Blender doit être fermé.

> **Windows et macOS** (non testés avec AddonRing) : sous Windows, téléchargez la version
> `.zip` et créez `portable` à côté de `blender.exe`. Sous macOS, il se place dans
> `Blender.app/Contents/Resources/`.

## 2. Installer AddonRing

**Créer le dossier hub**

1. Dans votre dossier `Blender`, à côté de `blender-5.3` (pas dedans), créez un dossier
   vide nommé `hub`. Vos plugins y seront gardés.

**Installer le plugin**

2. Sur la page GitHub, ouvrez [**Releases**](https://github.com/gwen-mkd/AddonRing/releases) et téléchargez le fichier `addonring-x.y.z.zip` (`x.y.z` est le
   numéro de version), pas *Source code*. **Ne le décompressez pas** : Blender lit le `.zip` lui-même.
3. Dans Blender, ouvrez **Edit > Preferences...** et cliquez sur **Get Extensions** à
   gauche (**1**). Si Blender propose **Allow Online Access**, cliquez dessus : l'étape 6 est
   alors déjà faite.
4. Cliquez sur la petite **flèche vers le bas, en haut à droite** de cette fenêtre (**2**),
   puis sur **Install from Disk...** (**3**).

![Get Extensions, la flèche, puis Install from Disk](docs/images/install-from-disk.png)

5. Une fenêtre de fichiers s'ouvre. Trouvez le `.zip` et cliquez une fois dessus. Si un choix
   **Repository** s'affiche, gardez **User Default**. Cliquez ensuite sur **Install from
   Disk**.
6. Toujours dans les préférences, cliquez sur **System** à gauche (**1**) et cochez
   **Allow Online Access** (**2**), dans la partie *Network*. Sans cela, AddonRing ne peut ni
   chercher les mises à jour ni télécharger.

![System, puis Allow Online Access](docs/images/online-access.png)

**Ouvrir le panneau**

7. Fermez les préférences. Placez la souris sur la grande vue 3D (là où il y a un cube) et
   appuyez sur la touche **N**. Un panneau s'ouvre à droite.
8. Sur le bord de ce panneau, des noms sont écrits à la verticale (*Item*, *Tool*, *View*).
   Cliquez sur **AddonRing** (**1**).
9. Au début, le panneau est étroit : placez la souris sur son bord gauche (**2**) et tirez
   pour l'élargir.

![L'onglet AddonRing et le bord à tirer](docs/images/open-panel.png)

Si le panneau affiche « Hub folder not found », cliquez sur **Choose hub folder** et
montrez-lui le dossier `hub` de l'étape 1.

## 3. Obtenir votre clé API Superhive

*Vous n'achetez pas sur Superhive ? Sautez cette étape et allez à
[Ajouter des plugins à la main](#ajouter-des-plugins-à-la-main).*

Une **clé API** est un long code, comme un mot de passe, qui permet à AddonRing de voir la
liste de vos achats et de les télécharger pour vous. À faire une seule fois.

**Sur le site de Superhive**

1. Ouvrez <https://superhivemarket.com> dans votre navigateur internet et connectez-vous avec
   le compte qui a servi à acheter vos plugins.
2. Cliquez sur votre **avatar** (votre image ronde, en haut à droite), puis sur **Settings**.
3. Dans la page des réglages, cliquez sur **API Tokens**. *Token* est juste un autre mot pour
   la clé.
4. Cliquez sur **Generate New Token**. Si le site demande un nom, écrivez `AddonRing` : il
   sert seulement à la reconnaître.
5. Un long code apparaît. **Copiez-le tout de suite**, en entier : le site ne le montre qu'une
   fois. Si vous l'avez raté, ce n'est pas grave : générez-en un nouveau.

**Dans Blender**

6. Ouvrez **Edit > Preferences...** et cliquez sur **Add-ons** à gauche (**1**).
7. Dans le champ de recherche en haut, écrivez `AddonRing` (**2**). Cliquez sur la petite
   flèche devant son nom (**3**) pour ouvrir ses réglages.

![Add-ons, le champ de recherche et la petite flèche](docs/images/find-settings.png)

   Raccourci : tant qu'il n'y a pas de clé, le panneau AddonRing montre une ligne avec un bouton
   **Open preferences** (**1** ci-dessous) qui vous y emmène directement. Vous n'utilisez pas
   Superhive ? Laissez cette ligne, tout le reste marche sans clé.

![La ligne affichée tant qu'il n'y a pas de clé](docs/images/no-key.png)

8. Cliquez dans le champ **Superhive API key** (**1** ci-dessous), appuyez sur **Ctrl+V** pour coller le code,
   puis sur **Entrée**. Vous voyez des étoiles à la place du code : c'est normal, il est
   caché.

![Le champ de la clé API dans les préférences](docs/images/api-key.png)

9. Cliquez sur **Save Preferences** en bas à gauche (**2** ci-dessus). Si vous ne le voyez pas, cliquez sur le
   menu à trois traits au même endroit. Sinon, Blender risque d'oublier la clé.

**Vérifier que tout marche**

10. Fermez les préférences et cliquez sur **Refresh** dans le panneau AddonRing. Après un moment,
    vos achats s'affichent dans la liste. Rien n'est téléchargé.

**Gardez cette clé pour vous : elle ouvre la porte à vos achats.**

- Ne la mettez jamais dans une capture d'écran, un message, un rapport de bug ou un site
  public.
- Blender l'enregistre dans un fichier nommé `userpref.blend`, dans `portable/config/`, **sans
  la protéger**. Ne donnez jamais ce fichier ni votre dossier `portable` à quelqu'un. Les
  archives de sauvegarde faites avant une petite mise à jour de Blender la contiennent aussi.
- Quelqu'un a pu la voir ? Retournez sur la même page de Superhive, supprimez la clé et
  générez-en une nouvelle.

## 4. Au quotidien

Tout se passe dans le panneau AddonRing (touche **N**, onglet **AddonRing**). Il y a **une seule
liste**, avec une ligne par plugin ou produit, et **un seul bouton par ligne**, qui fait ce qui
est utile : Download (télécharger), Install (installer) ou Update (mettre à jour).

Chaque ligne montre :

| Colonne | Ce qu'elle dit |
|---|---|
| **Name** | Le plugin ou le produit. Le petit carré de couleur donne son état (voir plus bas). |
| **Type** | Plugin, Assets, Documentation, Course (formation), Video, ou une étiquette à vous. |
| **Installed** | La version dans ce Blender, ou un tiret si le plugin n'est pas installé. |
| **Available** | La meilleure version pour ce Blender et votre système. *Superhive* : vous l'avez achetée, mais pas encore téléchargée ; *in hub* : le fichier est sur votre disque. |
| *Bouton* | **Download** (dans votre hub), puis **Install** ou **Update** (dans Blender). Quand il n'y a rien à faire, un mot dit pourquoi (*Up to date*, à jour...). |
| *Dossier* | Ouvre le dossier du produit dans votre hub. Grisé quand le hub n'a rien de ce produit. |

Quand le panneau est étroit, Type et Installed passent sous la liste, dans **Selected item** :
élargissez le panneau pour voir toutes les colonnes.

**Ce que veulent dire les couleurs**

- **Vert** : à jour.
- **Orange** : une version plus récente est disponible.
- **Rouge** : pas prévu pour cette version de Blender.
- **Bleu** : un fichier gardé sur votre disque qui n'est pas un plugin (modèles, textures,
  documents).
- **Violet** : installé depuis un dépôt en ligne de Blender, comme son site officiel.
- **Gris** : pas installé, ou rien à comparer.

### Voir les nouveautés

1. Cliquez sur **Refresh** (**1**). AddonRing lit votre dossier hub, puis vos achats sur
   Superhive si vous lui avez donné votre clé. **Il ne télécharge rien.**

![Le bouton Refresh](docs/images/refresh.png)

2. Une barre montre l'avancement. Vous pouvez continuer à travailler, ou cliquer sur **Cancel**
   (**1**) pour arrêter.

![La barre d'avancement et Cancel](docs/images/progress.png)

Les plugins installés sont lus en premier, et la liste se remplit pendant la lecture : vous voyez
vite vos mises à jour. À la fin, une ligne dit combien de temps cela a pris. Si vous annulez, ce
qui a déjà été lu est gardé.

Avec beaucoup d'achats, cela prend environ une minute, parfois plus : Superhive demande aux
programmes de ne pas aller trop vite, et AddonRing obéit. Superhive n'est lu que lorsque vous
cliquez. Juste après l'ouverture de Blender, seul le dossier hub est lu tout seul.

La date de dernière mise à jour d'un produit (*Last update on Superhive*) n'est pas lue par
**Refresh**, pour qu'il reste court. Cliquez sur la ligne, puis sur **Refresh** à côté de **Last update** : la date et les
nouvelles versions de ce produit sont lues.

Le résultat de votre dernière action s'affiche tout en haut, à côté du titre *AddonRing*. Un
message long ou un problème s'affiche en entier sous **Refresh**.

### Installer ou mettre à jour un plugin

Il faut un ou deux clics, selon l'endroit où est le fichier :

1. Le bouton dit **Download** (**1**) : la version est sur Superhive, mais pas encore sur votre
   disque. Cliquez dessus : le fichier est enregistré dans votre hub. **Rien n'est encore
   installé.**
2. Le bouton dit ensuite **Install**, ou **Update** si une version plus ancienne est installée (**1**
   sur la deuxième image). Cliquez dessus et confirmez : le plugin va dans Blender.

![Download, la flèche et une ancienne version](docs/images/update-plugin.png)

![Une fois téléchargé, le bouton dit Update](docs/images/update-ready.png)

Une fenêtre dit toujours ce qui va être installé :

![La confirmation avant une installation](docs/images/update-dialog.png)

Vous pouvez donc aussi garder une version dans votre hub sans l'installer : arrêtez-vous après la
première étape.

> **La règle d'or : après beaucoup de changements, enregistrez votre travail, fermez Blender et
> rouvrez-le.** Par expérience, on a souvent des problèmes quand on ne le fait pas, et parfois une seule
> mise à jour suffit à en créer. C'est vrai pour les versions actuelles de Blender (5.2 et 5.3) ; une
> version future n'en aura peut-être plus besoin. AddonRing ne redémarre jamais Blender tout seul.

**Pour choisir une autre version**, cliquez sur la petite flèche devant le nom (**2**). Toutes ses
versions apparaissent, de la plus récente à la plus ancienne, chacune avec son bouton : **Install**
pour celles de votre hub (**3**), même une ancienne, **Download** pour les autres.

**Linux, macOS, Windows ?** Certains plugins ont un fichier par système : AddonRing propose celui
du vôtre. Les fichiers des autres systèmes restent visibles sous la flèche, avec le nom de leur
système. Vous pouvez les télécharger dans votre hub (**Download**), par exemple pour un autre
ordinateur, mais ils n'ont pas de bouton Install ici. D'autres plugins ont un seul fichier qui
marche sur les trois : il est alors écrit *Linux, macOS, Windows*, et il n'y a rien à choisir.

Un **panneau d'avertissement** dans la
colonne *Available* veut dire qu'une version plus récente existe, mais ne va pas avec votre
Blender : cliquez sur la ligne pour lire laquelle. **Choose...** sur le bouton veut dire que
le produit contient plusieurs plugins : cliquez dessus pour les voir.

### Retirer un plugin

1. Cliquez sur la petite flèche devant son nom.
2. Sur la ligne de la version installée, cliquez sur **Uninstall** (**1**).

![Uninstall et le dossier du plugin installé](docs/images/uninstall.png)

3. Une fenêtre demande de confirmer. **Uninstall** retire le plugin de Blender, **Cancel** ne
   change rien.

![La confirmation avant de retirer un plugin](docs/images/uninstall-dialog.png)

Le plugin est retiré de Blender seulement : **son fichier reste dans le hub**, vous pouvez donc le
réinstaller. Si le hub n'a pas de fichier de cette version, la fenêtre le dit avant que vous
confirmiez.

L'icône de dossier sur la même ligne (**2**) ouvre le dossier où Blender a installé le plugin.
Celle de la ligne principale ouvre son dossier dans votre hub, là où sont les fichiers `.zip`.

### Trouver une ligne

Écrivez un mot dans **Search**, ou choisissez un type ou une catégorie dans les deux listes en
dessous.

**Show updates** (**1**) montre seulement les plugins qui ont une mise à jour à faire ; le nombre dit
combien. Il se combine avec les autres filtres. Cliquez de nouveau pour revoir toute la liste.

![Seulement les mises à jour](docs/images/updates-only.png)

**Update All** (**2**) est toujours là. Il met à jour tous les plugins installés qui ont une mise à jour à
faire dans les cases cochées de **Repositories**, quoi que vous ayez écrit dans **Search** ou choisi dans
les listes. Il est gris quand il n'y a rien à faire :

1. Une fenêtre montre d'abord tous les plugins qui vont être mis à jour, même s'il n'y en a qu'un : la
   version actuelle, la nouvelle et d'où elle vient. Faites défiler si la liste est longue. Rien ne
   commence avant que vous cliquiez sur **Update All** dans cette fenêtre, et **Cancel** ne change rien.

![La liste à vérifier avant Update All](docs/images/update-all.png)

2. Les fichiers qui sont seulement sur Superhive vont dans votre hub, puis les plugins sont installés l'un
   après l'autre. **Cancel** arrête avant le suivant.
3. Le résultat dit ce qui a été mis à jour. Si l'un échoue, les autres continuent, et la raison s'affiche.

Il n'y a que des plugins installés, jamais un plugin ignoré, ni une version qui n'est pas prévue pour
votre Blender. Un plugin que vous avez désactivé dans Blender est mis à jour et reste désactivé.

Pensez ensuite à la **règle d'or** : enregistrez votre travail, fermez Blender et rouvrez-le (voir
*Installer ou mettre à jour un plugin*).

### Changer le type d'une ligne

AddonRing devine le type de chaque produit. S'il se trompe, cliquez sur le type (**1**) et
choisissez-en un autre.

![Le menu Type](docs/images/type-menu.png)

- Seul un **Plugin** peut être installé. Tous les autres types sont seulement à télécharger.
- **+ New label...** crée un type à vous, par exemple *Presets*.

Changer un type ne déplace et n'efface aucun fichier.

### Cacher ce qui ne vous sert pas

Dans le même menu, **Ignore** (**2** ci-dessus) cache la ligne, et Superhive n'est plus lu pour
elle. Le même bouton **Ignore** est dans **Selected item**, à côté de **Download files...**. Son type ne change pas : une formation ignorée reste une formation.

Pour la remettre, cochez **Show ignored** au-dessus de la liste (**1**) : une icône orange le
signale, et la liste montre alors
**seulement** les lignes ignorées. Ouvrez le menu de la ligne et choisissez **Stop ignoring**
(**2**). Décochez **Show ignored** pour revenir à la liste normale.

![Show ignored, puis Stop ignoring](docs/images/show-ignored.png)

### Choisir les dépôts que vous voyez

Au départ, la liste montre seulement votre hub et Superhive. Pour ranger aussi les autres plugins de
votre Blender, ouvrez **Repositories** (**1**) et cochez ce que vous voulez voir. Le nombre indique
combien il y a de plugins.

![Le menu Repositories](docs/images/repositories.png)

| Case | Ce qu'elle montre |
|---|---|
| **AddonRing** | Tout ce qui est dans votre hub, d'où que cela vienne : vos achats Superhive, les fichiers `.zip` ajoutés à la main, et les plugins installés à la main (**Not in hub**) |
| **extensions.blender.org** | Les plugins installés depuis le site officiel de Blender |
| Vos autres dépôts | Une case chacun, avec le nom qu'il a dans Blender |
| **Same author as AddonRing** | AddonRing lui-même. Si vous utilisez un dépôt de développement, il est sous le nom de ce dépôt |
| **Built into Blender** | Les add-ons livrés avec Blender que vous avez activés, sans ses imports, ses exports et ses outils internes |

![Avec deux cases de plus](docs/images/repositories-list.png)

Ces plugins reçoivent une catégorie comme les autres. La plupart n'ont pas de bouton : un mot dit qui
s'en occupe, par exemple **Built-in**.

Les plugins d'un **dépôt en ligne** (extensions.blender.org ou un autre) peuvent être mis à jour ici. Une
fois sa case cochée, **Refresh** demande aussi à Blender ce qu'il y a de nouveau, et **Update** apparaît sur
la ligne. Vous confirmez, puis c'est Blender qui télécharge et installe la nouvelle version. Rien ne se met
à jour tout seul, et ces plugins ne sont pas copiés dans votre hub. Il faut que **Allow Online Access** soit
activé dans Blender.

- **Ces cases ne changent que la liste.** AddonRing n'active et ne désactive jamais un dépôt de
  Blender, ce qui désactiverait ses plugins.
- **Pour ajouter ou retirer un dépôt**, cliquez sur **Manage repositories...** (**2**) : les préférences de
  Blender s'ouvrent sur **Get Extensions**. Ouvrez le menu **Repositories** en haut à droite de cette page,
  ajoutez le vôtre avec **+**, puis cliquez sur **Refresh** dans AddonRing : sa case apparaît dans le menu.
- Une mise à jour n'est jamais cachée sans le dire : un plugin qui est aussi dans votre hub reste avec
  le hub, et si vous décochez **AddonRing**, une ligne dit combien de mises à jour attendent.
- Vous cherchez un plugin dont la case n'est pas cochée ? Une ligne dit **1 more in Repositories**.

### Télécharger ce qui n'est pas un plugin

Pour des textures, des formations, de la documentation, d'anciennes versions...

1. Cliquez sur **Download** sur la ligne (**1**). Pour un plugin, cliquez sur sa ligne, puis sur
   **Download files...** sous *Selected item* (**2**) : certains ont des fichiers en plus.

![Les deux boutons Download](docs/images/download-files.png)

   Le nombre dans le bouton compte seulement les fichiers de ce produit qui ne sont pas sur votre
   disque, souvent d'anciennes versions. Vous n'êtes pas obligé de les prendre.

2. Cochez les fichiers voulus (**1**), la version la plus récente est en haut. Regardez la taille
   totale sous la liste : certains fichiers sont très lourds. *Downloaded* indique ceux que vous avez
   déjà. La petite flèche sous la liste ouvre un champ de recherche.
3. Cliquez sur **Download** (**2**). Rien n'est téléchargé avant, et rien n'est installé.

![La liste des fichiers du produit](docs/images/download-files-list.png)

La fenêtre dit où iront les fichiers. Vous n'avez rien à choisir :

- dans le dossier du produit, dans votre hub ;
- **les formations et les vidéos** sont trop lourdes pour le hub : elles vont dans le **Courses
  folder** des [réglages](#réglages), avec aussi un dossier par produit.

Le dossier est créé si besoin, et un fichier existant n'est jamais écrasé. L'icône de dossier au
bout de la ligne permet ensuite de l'ouvrir.

### Ajouter des plugins à la main

Pour les plugins que vous avez téléchargés vous-même, sur n'importe quel site :

1. Dans le panneau, cliquez sur **Open hub folder** (**1** ci-dessous) : votre gestionnaire de
   fichiers ouvre le dossier `hub`.
2. Copiez-y le fichier `.zip` du plugin. **Ne le décompressez pas.** Vous pouvez faire un
   sous-dossier par plugin pour bien ranger, mais ce n'est pas obligatoire.
3. De retour dans Blender, cliquez sur **Refresh** (**2**). (Sinon, il apparaîtra au prochain
   démarrage de Blender.)
4. Cliquez sur **Install** sur sa ligne.

![Open hub folder et Refresh](docs/images/hub-folder.png)

**Pour le mettre à jour plus tard**, mettez le nouveau `.zip` à côté de l'ancien et cliquez sur
**Refresh** : la ligne passe en orange et son bouton devient **Update**. Le nom du fichier n'a pas
d'importance, AddonRing lit la version à l'intérieur.

Deux limites : un `.zip` rangé plus profond qu'un sous-dossier n'est pas vu, et un plugin fait
d'un seul fichier `.py` n'est pas reconnu (utilisez **Install from Disk...** dans Blender, comme
à l'étape 2).

### Ranger vos plugins par catégorie

Cliquez sur un plugin installé, puis sur ses catégories sous **Selected item**. Un plugin peut en
avoir plusieurs. La liste déroulante au-dessus des lignes permet ensuite de n'en voir qu'une.

Le bouton en forme d'engrenage ouvre la liste de vos catégories : écrivez un nom et cliquez sur
**Add** pour en ajouter une, ou sur la corbeille pour en supprimer une.

![La liste des catégories](docs/images/categories.png)

L'icône apparaît aussi devant le nom du plugin dans la liste. S'il a plusieurs catégories, c'est
l'icône de la première qui en a une. Dans un panneau très étroit, elle n'apparaît que dans
**Selected item**.

Le crayon (**1**) change le nom d'une catégorie et son icône. Ses plugins y restent rangés. La
fenêtre montre les icônes courantes. **All icons** montre toutes celles de Blender, page par page.
Vous pouvez aussi écrire un mot anglais dans **Search**, par exemple *bone* (os) ou *light*
(lumière), pour chercher parmi toutes.

![Le nom et l'icône d'une catégorie](docs/images/category-edit.png)

**Vous utilisez l'add-on [Clean Panels](https://superhivemarket.com/products/clean-panels), d'Amandeep ?** Il existe
aussi en version [Clean Panels Pro](https://superhivemarket.com/products/clean-panels-pro), celle avec
laquelle AddonRing a été testé (7.1.0), et il a
[sa propre documentation](https://rantools.github.io/clean-panels/), en anglais. Il peut filtrer les onglets de la barre latérale par
groupe. Vous pouvez avoir les mêmes groupes des deux côtés, avec les mêmes noms et les mêmes icônes.
C'est facultatif : sans Clean Panels, cette partie n'apparaît pas et les catégories marchent de la
même façon.

Tout est dans la partie **Clean Panels**, sous *Selected item*. Elle est fermée au départ : cliquez
sur son titre pour l'ouvrir.

#### De Clean Panels vers AddonRing

Si vous avez déjà fait vos groupes dans Clean Panels :

1. Cliquez sur **Import from Clean Panels...** (**1**).

![Le bouton d'import](docs/images/clean-panels-button.png)

2. Pour chaque groupe, choisissez la catégorie où il va (**1**), une nouvelle, ou *Do not import*
   (ne pas importer).
3. Vérifiez les plugins (**2**). Ceux qui ont déjà une catégorie ne sont pas cochés : cochez-les
   seulement si vous voulez leur ajouter celle-ci.
4. Cliquez sur **Import** (**3**).

![L'aperçu de l'import](docs/images/clean-panels.png)

Les catégories sont seulement ajoutées, jamais retirées, et Clean Panels n'est pas modifié. Une
catégorie sans icône prend celle de son groupe. Si vous
changez vos groupes plus tard, refaites l'import. Si une nouvelle version de Clean Panels range ses
groupes autrement, AddonRing le dit et ne change rien.

#### D'AddonRing vers Clean Panels

Vous rangez vos plugins une seule fois, dans AddonRing, puis vous donnez le résultat à Clean
Panels. AddonRing ne touche jamais à Clean Panels : il crée seulement un fichier, et c'est vous
qui le chargez.

1. **Faites d'abord votre sauvegarde.** Ouvrez **Edit > Preferences > Add-ons**, trouvez Clean
   Panels, ouvrez ses réglages et son onglet **Config**, puis cliquez sur **Export Config** et
   choisissez où enregistrer le fichier. C'est lui qui permet de revenir en arrière si le résultat ne
   vous plaît pas.
2. Dans le panneau AddonRing, cliquez sur **Create Clean Panels file...** (**1**).

![Le bouton qui crée le fichier](docs/images/clean-panels-file-button.png)

3. Une fenêtre vous rappelle de faire votre sauvegarde. Cliquez sur **Choose where to save...** : une
   deuxième fenêtre s'ouvre sur votre dossier hub, avec un nom déjà rempli,
   `clean-panels-5.3-addonring.json` (`5.3` est votre Blender). Allez dans un autre dossier si vous
   préférez, puis cliquez sur **Save for Clean Panels**.

![Les étapes](docs/images/clean-panels-file.png)

   Si un plugin que vous avez rangé n'a pas d'onglet à montrer, la fenêtre dit pourquoi : il est
   désactivé dans Blender (**turned off**), ou pas prévu pour cette version (**not made for**). Il reste
   dans son groupe et réapparaît dès qu'il marche. AddonRing n'active et ne désactive rien à votre place.

![Deux plugins sans onglet](docs/images/clean-panels-absent.png)

   Le panneau montre ensuite où est le fichier. Vous pouvez aussi choisir
   un autre fichier Clean Panels qui existe déjà : AddonRing demande avant de le remplacer (**Replace**),
   car c'est peut-être votre sauvegarde. **Cancel** ne change rien. Il n'écrit jamais par-dessus un
   fichier qui ne vient pas de Clean Panels, ni par-dessus `CP-Config.json`, les réglages que Clean
   Panels utilise.

![La question avant de remplacer un fichier](docs/images/clean-panels-replace.png)

4. De retour dans l'onglet **Config** de Clean Panels, cliquez sur **Import Config** et choisissez ce
   fichier.

Le résultat ne vous plaît pas ? Cliquez de nouveau sur **Import Config** et choisissez votre
sauvegarde.

**Ne confondez pas les deux fichiers :**

| | Votre sauvegarde | Le fichier d'AddonRing |
|---|---|---|
| **Créé par** | Clean Panels, avec **Export Config** | AddonRing, avec **Create Clean Panels file...** |
| **Où** | Là où vous voulez, sous le nom que vous voulez | Là où vous voulez, `clean-panels-5.3-addonring.json` dans votre dossier hub si vous ne changez rien |
| **Ce qu'il contient** | Vos réglages de Clean Panels, tels qu'ils étaient | Les mêmes réglages, où les groupes suivent vos catégories et vos icônes d'AddonRing |
| **À quoi il sert** | Seulement à revenir en arrière | C'est lui qu'il faut charger dans Clean Panels, avec **Import Config** |

Vous n'avez aucun fichier à donner à AddonRing : il lit tout seul les réglages actuels de Clean
Panels, et ne les modifie jamais. Refaites le fichier chaque fois que vos catégories
changent. Import Config remplace tous les réglages de Clean Panels par ceux du fichier : si vous
changez quelque chose dans Clean Panels, refaites le fichier avant de l'importer.

- Un groupe qui a le même nom, ou le même sens (*Fx* et *Effects*, *Rig* et *Rigging*, *Edit* et
  *Modeling*), prend le nom utilisé dans AddonRing, et son icône si vous en avez choisi une.
- Les groupes qui n'existent que dans Clean Panels, et les plugins sans catégorie dans AddonRing,
  restent tels quels.
- Ce qui est caché dans AddonRing l'est aussi ici. Un plugin **ignoré** n'est pas dans la fenêtre
  d'import et sort de ses groupes dans le fichier. Il garde ses catégories : cliquez sur **Stop
  ignoring** et il revient. Un plugin dont la case n'est pas cochée dans **Repositories** n'est pas
  ajouté, mais s'il est déjà dans un groupe de Clean Panels, il y reste.
- Un plugin sans onglet dans la barre latérale n'a rien à filtrer : il n'est pas ajouté.
- Chaque Blender a ses propres réglages Clean Panels : faites-le une fois dans chacun.

### Faire une mise à jour majeure de Blender

1. Choisissez l'icône de son lanceur dans la liste (**1**).
2. Cliquez sur **Install 5.4.0 next to this version** (**2**).

![La liste des icônes et le bouton d'installation](docs/images/launcher-icon.png)

3. Une fenêtre résume ce qui va être fait. Cliquez sur **Install** pour commencer, ou sur
   **Cancel** pour annuler.

![La confirmation avant l'installation](docs/images/install-dialog.png)

### Essayer un plugin que Blender refuse

**Try anyway** permet à un vieux plugin de continuer à marcher dans un Blender plus récent, quand son
auteur a fixé une version maximum. Sa ligne est alors rouge. Cliquez sur la ligne, puis sur **Try anyway**
(**1**), et testez-le sur une copie de votre travail. **Restore** apparaît ensuite au même endroit pour
revenir en arrière.

> **À vos risques et périls.** L'auteur n'a pas prévu le plugin pour ce Blender. Certains marchent bien,
> d'autres seulement en partie ou pas du tout : c'est au cas par cas. S'il ne marche pas, cliquez sur
> **Restore** et cherchez une version plus récente.

![Le bouton Try anyway](docs/images/try-anyway.png)

### Ouvrir votre nouveau Blender

Après une mise à jour majeure, votre dossier `Blender` contient :

- un nouveau dossier, `blender-5.4` : le nouveau Blender, avec vos plugins et vos réglages ;
- un nouveau fichier, `Blender 5.4.desktop` : son lanceur. Double-cliquez dessus pour ouvrir le
  nouveau Blender. Si votre système refuse, faites un clic droit dessus et choisissez
  **Autoriser l'exécution** (ou l'option du même genre dans *Propriétés*).

**Pour le trouver dans le menu de vos applications**, ouvrez un *terminal* (la fenêtre où l'on
tape des commandes), copiez cette ligne, collez-la avec **Ctrl+Maj+V** et appuyez sur **Entrée**.
Remplacez `5.4` par votre version, et `~/Blender` si votre dossier est ailleurs (`~` veut dire
votre dossier personnel) :

```bash
ln -s ~/Blender/"Blender 5.4.desktop" ~/.local/share/applications/blender-5.4.desktop
```

Si l'icône n'apparaît pas tout de suite, fermez puis rouvrez votre session.

**Vos propres icônes** : créez un dossier `icons` dans votre dossier `Blender` et mettez-y des
images `.svg`. Elles apparaissent dans la liste à côté du bouton d'installation.

## Réglages

Pour les ouvrir : **Edit > Preferences...**, **Add-ons** à gauche, cherchez `AddonRing`, puis
cliquez sur la petite flèche devant son nom. **Vous pouvez tout laisser tel quel**, sauf la clé
API si vous utilisez Superhive.

| Réglage | À quoi il sert | Par défaut |
|---|---|---|
| Hub folder | Votre bibliothèque de plugins | `hub`, à côté du dossier de Blender |
| Superhive API key | Voir l'étape 3 | vide |
| Courses folder | Où vont les formations et les vidéos, un dossier par produit | dans votre dossier de téléchargements |
| New Blender versions | Où une mise à jour majeure crée le dossier `blender-X.Y` | à côté du dossier de Blender |
| Launchers | Où son fichier `.desktop` est créé | à côté du dossier de Blender |
| Launcher icons | Icônes SVG proposées dans la liste | `icons`, à côté du dossier de Blender |
| Backups | Archives faites avant une mise à jour mineure | `old`, à côté du dossier de Blender |

![Les dossiers des mises à jour de Blender](docs/images/folders.png)

Changer un dossier ne déplace jamais les fichiers déjà présents. Un dossier
inutilisable s'affiche en rouge, et la mise à jour refuse de démarrer. Un champ vidé
reprend sa valeur par défaut.

## Problèmes

- **« Online access is disabled »** : cochez **Allow Online Access** dans
  Preferences > System.
- **Refresh refuse la clé** : collez-la de nouveau, sans espace avant ni après, ou
  générez-en une nouvelle.
- **« This Blender has no portable folder »** : voir l'étape 1.
- **« ... was updated: restart Blender to finish »**, avec une icône orange : ce n'est pas une erreur, le
  plugin est bien à jour. Une partie de l'ancien est encore en mémoire : enregistrez votre travail, fermez
  Blender et rouvrez-le. La petite icône à droite donne la raison.

  ![Le conseil de redémarrer Blender](docs/images/restart.png)

- **« ... is damaged: nothing was changed »** : le `.zip` de votre hub est incomplet. Supprimez-le, puis
  téléchargez-le de nouveau. La version installée marche toujours.
- **« Old copy »** (ancien exemplaire) sur une ligne : le plugin est passé à un nouveau format, ou son auteur
  a changé son nom interne, et le nouveau est installé à côté. Ouvrez la ligne et cliquez sur **Uninstall**
  pour retirer l'ancien quand vous n'en avez plus besoin.
- **La liste est vide après une mise à jour d'AddonRing** : cliquez sur **Refresh**.
- **Le nouveau Blender ne marche pas bien** : après une mise à jour mineure, extrayez
  l'archive du dossier `old` ; après une mise à jour majeure, votre ancien Blender est
  toujours là.

### Un plugin ne marche pas

Pour installer, mettre à jour et désinstaller un plugin, AddonRing utilise les fonctions officielles de
Blender, les mêmes que celles de ses préférences. Si une installation se passe mal, ou si un plugin a un
problème :

1. Enregistrez votre travail, fermez Blender et rouvrez-le.
2. Si le problème est toujours là, désinstallez le plugin, redémarrez Blender, puis réinstallez-le
   proprement. Ses réglages peuvent être perdus : notez-les ou exportez-les avant, si le plugin le permet.
3. Si ça continue, merci de contacter l'auteur du plugin : lui seul peut le corriger.

AddonRing n'est pas responsable des plugins, ni d'une installation qui se passe mal.

Deux choses ne passent pas par ces fonctions de Blender : **Try anyway**, qui change la limite de version
dans le fichier du plugin (**Restore** la remet), et une **mise à jour majeure**, qui copie votre dossier
`portable`, plugins compris, dans le nouveau Blender.

## Contribuer ou reprendre le projet

Vous aimeriez qu'AddonRing marche sous Windows ou macOS, l'améliorer, ou le faire vivre dans le
temps ? Vous êtes les bienvenus.

- **Pour en parler**, écrivez dans l'onglet [**Discussions**](https://github.com/gwen-mkd/AddonRing/discussions) de la page GitHub.
- **Pour proposer du code**, envoyez une *pull request* : elle est lue avant d'être acceptée ou non.
- **Pour reprendre le projet**, ou une version pour un autre système, dites-le dans Discussions.

Merci de le savoir avant de commencer : **le travail que vous prenez est à votre charge**. Le code,
les tests sur votre système et la suite (corrections, nouvelles versions de Blender, questions de
vos utilisateurs) sont entre vos mains ; l'auteur ne les fera pas à votre place. Les réponses
viennent quand le temps le permet, sans délai promis.

Vous pouvez aussi faire votre propre **fork** sans demander à personne, sous la même licence.

**Si vous partagez un fork, ou du code pris dans AddonRing, vous devez citer l'auteur et la source** :
gardez le fichier [NOTICE](NOTICE) et sa ligne de copyright. La licence permet cette condition (GPL-3.0,
section 7(b)). Par exemple :

> Basé sur AddonRing, par gwen-mkd : https://github.com/gwen-mkd/AddonRing (GPL-3.0-or-later)

## Détails

**Mises à jour de Blender.** La liste des versions publiques est lue une fois au
démarrage, et avec la flèche ronde au bout de la ligne, sur download.blender.org. Une archive est
toujours vérifiée avec sa somme SHA-256 officielle. Une mise à jour mineure ne touche
jamais à `portable/`. Une mise à jour majeure n'écrase jamais un dossier ni un lanceur
existant.

**Hub.** Un dossier par produit. Les versions et les limites de Blender sont lues dans
chaque archive, pas dans son nom. Les fichiers du hub ne sont jamais supprimés. Vos
choix (ignorés, catégories, types) sont dans `__CONFIG/catalog.json` ; s'il est
illisible, il n'est jamais écrasé et le panneau vous prévient.

**Refresh.** Lit le dossier hub, puis vos achats, sans rien télécharger. Les plugins installés passent
en premier, trois lectures à la fois, espacées ; si le site répond « trop de demandes », tout ralentit. Les produits ignorés ne sont
jamais lus.

**Version proposée.** La plus récente qui va avec ce Blender et ce système, prise dans le hub, ou
sur Superhive si elle y est plus récente. Une fois téléchargée dans le hub, l'archive est
relue, et le panneau vous prévient si elle ne convient pas. Chaque
téléchargement est contrôlé, et un fichier existant n'est jamais écrasé.

**Try anyway.** Pour un plugin installé que Blender refuse à cause de la version
maximum fixée par son auteur. Seul le fichier `blender_manifest.toml` de ce plugin est
modifié, l'original est gardé à côté, et **Restore** le remet. Un plugin qui se charge
ne marche pas forcément en entier : essayez sur une copie de votre scène.

**Installation.** Les extensions passent par l'installation de Blender. Les anciens add-ons
(`bl_info`) sont d'abord arrêtés, puis installés avec l'outil prévu pour eux, et gardent leurs réglages.
Une archive est relue en entier avant de remplacer quoi que ce soit : si elle est abîmée, rien ne change.
Un plugin est relié à ses fichiers par son identifiant, son produit Superhive ou son nom entier, jamais
par un nom qui lui ressemble seulement.

Le détail complet de chaque bouton est dans la
[référence en anglais](README.md#reference).

## Licence

Copyright (C) 2026 gwen-mkd. GPL-3.0-or-later, voir [LICENSE](LICENSE), avec la mention de l'auteur à
conserver, voir [NOTICE](NOTICE). Fourni sans aucune garantie.
