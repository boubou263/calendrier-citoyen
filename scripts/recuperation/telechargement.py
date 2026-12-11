"""
Outil générique de téléchargement, utilisable pour toutes les sources
(Assemblée nationale aujourd'hui, Sénat ou autres plus tard).

Principe de sécurité : on télécharge d'abord dans un fichier temporaire,
on vérifie qu'il est complet, et seulement ensuite on remplace l'ancien
fichier. Ainsi, si le téléchargement échoue, on garde la version précédente.
"""

import os
import time
import urllib.error
import urllib.request
import zipfile

# Nom sous lequel notre script se présente aux sites consultés.
AGENT_UTILISATEUR = "CalendrierCitoyen/1.0 (recuperation de donnees ouvertes)"

# Nombre d'essais avant d'abandonner, et pause entre deux essais (en secondes).
NOMBRE_ESSAIS = 3
PAUSE_ENTRE_ESSAIS = 10

# Temps maximum d'attente d'une réponse du serveur (en secondes).
DELAI_MAXIMUM = 120


class ErreurTelechargement(Exception):
    """Erreur levée quand un fichier n'a pas pu être téléchargé correctement."""


def telecharger_zip(url, chemin_destination):
    """
    Télécharge l'archive .zip située à `url` et l'enregistre dans
    `chemin_destination`. Réessaie plusieurs fois en cas de problème.

    Renvoie la taille du fichier en octets.
    Lève ErreurTelechargement si tous les essais échouent.
    """
    dossier = os.path.dirname(chemin_destination)
    os.makedirs(dossier, exist_ok=True)
    chemin_temporaire = chemin_destination + ".partiel"

    derniere_erreur = None
    for essai in range(1, NOMBRE_ESSAIS + 1):
        try:
            _telecharger_vers(url, chemin_temporaire)
            _verifier_zip(chemin_temporaire)
            # Tout est bon : on remplace l'ancien fichier par le nouveau.
            os.replace(chemin_temporaire, chemin_destination)
            return os.path.getsize(chemin_destination)
        except Exception as erreur:
            derniere_erreur = erreur
            print(f"    Essai {essai}/{NOMBRE_ESSAIS} échoué : {erreur}")
            if essai < NOMBRE_ESSAIS:
                print(f"    Nouvel essai dans {PAUSE_ENTRE_ESSAIS} secondes...")
                time.sleep(PAUSE_ENTRE_ESSAIS)

    # Tous les essais ont échoué : on nettoie le fichier incomplet.
    if os.path.exists(chemin_temporaire):
        os.remove(chemin_temporaire)
    raise ErreurTelechargement(
        f"Impossible de télécharger {url} après {NOMBRE_ESSAIS} essais "
        f"(dernière erreur : {derniere_erreur})"
    )


def _telecharger_vers(url, chemin):
    """Télécharge `url` dans le fichier `chemin`, en vérifiant la taille reçue."""
    requete = urllib.request.Request(url, headers={"User-Agent": AGENT_UTILISATEUR})
    with urllib.request.urlopen(requete, timeout=DELAI_MAXIMUM) as reponse:
        taille_annoncee = reponse.headers.get("Content-Length")
        with open(chemin, "wb") as fichier:
            # On lit par morceaux de 1 Mo pour ne pas surcharger la mémoire.
            while True:
                morceau = reponse.read(1024 * 1024)
                if not morceau:
                    break
                fichier.write(morceau)

    taille_recue = os.path.getsize(chemin)
    if taille_annoncee is not None and taille_recue != int(taille_annoncee):
        raise ErreurTelechargement(
            f"fichier incomplet ({taille_recue} octets reçus sur {taille_annoncee})"
        )


def _verifier_zip(chemin):
    """Vérifie que l'archive .zip est lisible et non abîmée."""
    try:
        with zipfile.ZipFile(chemin) as archive:
            fichier_abime = archive.testzip()
    except zipfile.BadZipFile:
        raise ErreurTelechargement("le fichier reçu n'est pas une archive .zip valide")
    if fichier_abime is not None:
        raise ErreurTelechargement(f"archive abîmée (fichier {fichier_abime})")


def telecharger_page(url, texte_attendu):
    """
    Télécharge une page web et renvoie son contenu (texte).
    Réessaie plusieurs fois en cas de problème.

    `texte_attendu` est un petit morceau de texte qui doit se trouver dans la
    page : s'il manque, la page n'a pas la forme prévue (site modifié, page
    d'erreur…) et on la refuse plutôt que d'en tirer des informations fausses.

    Lève ErreurTelechargement si tous les essais échouent.
    """
    derniere_erreur = None
    for essai in range(1, NOMBRE_ESSAIS + 1):
        try:
            requete = urllib.request.Request(url, headers={"User-Agent": AGENT_UTILISATEUR})
            with urllib.request.urlopen(requete, timeout=DELAI_MAXIMUM) as reponse:
                contenu = reponse.read().decode("utf-8", errors="replace")
            if texte_attendu not in contenu:
                raise ErreurTelechargement(f"la page ne contient pas « {texte_attendu} »")
            return contenu
        except ErreurTelechargement:
            # Page reçue mais pas de la forme attendue : réessayer ne changerait rien.
            raise
        except urllib.error.HTTPError as erreur:
            # 404 : la page n'existe pas. Inutile de réessayer.
            if erreur.code == 404:
                raise ErreurTelechargement(f"page introuvable (404) : {url}")
            derniere_erreur = erreur
        except Exception as erreur:
            derniere_erreur = erreur
        print(f"    Essai {essai}/{NOMBRE_ESSAIS} échoué pour {url} : {derniere_erreur}")
        if essai < NOMBRE_ESSAIS:
            time.sleep(PAUSE_ENTRE_ESSAIS)
    raise ErreurTelechargement(
        f"Impossible de télécharger {url} après {NOMBRE_ESSAIS} essais "
        f"(dernière erreur : {derniere_erreur})"
    )


def ecrire_texte(chemin, contenu):
    """Enregistre un texte, en passant par un fichier temporaire (jamais de fichier à moitié écrit)."""
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    temporaire = chemin + ".partiel"
    with open(temporaire, "w", encoding="utf-8") as fichier:
        fichier.write(contenu)
    os.replace(temporaire, chemin)
