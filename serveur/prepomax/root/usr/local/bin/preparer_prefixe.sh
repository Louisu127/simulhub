#!/bin/bash
# =============================================================================
# SimulHub serveur — kit de test — preparer_prefixe.sh
# Version : 0.1 (2026-12-14)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Rôle : créer une fois pour toutes le préfixe Wine de PrePoMax
# (Windows 10 + .NET Framework 4.8), selon la recette donnée par le
# développeur de PrePoMax sur son forum. Appelé par lancer_prepomax.sh,
# dans un terminal visible, parce que l'opération dure 10 à 30 minutes.
#
# Invariants :
#   B5. Le préfixe vit dans $WINEPREFIX (sous /config), jamais dans l'image.
#   B7. Le marqueur .prefixe_pret n'est écrit que si TOUTES les étapes ont
#       réussi : un préfixe à moitié installé est refait au démarrage suivant
#       au lieu de lancer PrePoMax dans un état douteux.
# =============================================================================
set -u

JOURNAL="$HOME/preparation_wine.log"
MARQUEUR="$WINEPREFIX/.prefixe_pret"

echo "Préparation du préfixe Wine pour PrePoMax (une seule fois)."
echo "Durée habituelle : 10 à 30 minutes. Journal : $JOURNAL"
echo

# Un préfixe incomplet (sans marqueur) est supprimé puis refait (B7).
if [ -d "$WINEPREFIX" ] && [ ! -f "$MARQUEUR" ]; then
    echo "Préfixe incomplet trouvé : suppression et nouvel essai."
    rm -rf "$WINEPREFIX"
fi

etape() {
    # Lance une étape, la journalise, et s'arrête au premier échec.
    echo ">>> $*" | tee -a "$JOURNAL"
    if ! "$@" >>"$JOURNAL" 2>&1; then
        echo "ÉCHEC de l'étape : $*" | tee -a "$JOURNAL"
        echo "Voir la fin du journal ci-dessous :"
        tail -n 30 "$JOURNAL"
        return 1
    fi
}

etape wineboot --init \
 && etape winetricks -q win10 \
 && etape winetricks -q dotnet48 \
 && touch "$MARQUEUR" \
 && echo "Préfixe prêt." | tee -a "$JOURNAL"
