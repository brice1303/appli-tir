#!/bin/sh
# Lot 5 : contrôle du dépôt public (clone local). Lecture seule : aucune commande git qui écrit.
# Les deux chaînes interdites sont écrites en morceaux pour que ce script ne les contienne pas lui-même.
R=/home/claude/depot/appli-tir
A="imp""act[ _.-]?p""ro"; B="zep""tiom"
cd $R
echo "1. commit du clone : $(git rev-parse --short HEAD) ; fichiers suivis : $(git ls-files | wc -l) ; modifications locales : $(git status --short | wc -l)"
echo "2. fichiers suivis dont le chemin contient replica : $(git ls-files | grep -ci replica)"
echo "3. chemins de tout l'historique contenant replica ou screens/ : $(git log --all --name-only --format= | sort -u | grep -ciE 'replica|screens/')"
echo "4. chaînes interdites, arbre de travail (lignes) : $(grep -rIiE -e "$A" -e "$B" --exclude-dir=.git . | wc -l)"
echo "5. chaînes interdites, git log -p des deux derniers commits (lignes) : $(git log -p -2 | grep -ciE "$A|$B")"
echo "6. chaînes interdites, tout l'historique, messages compris (lignes) : $(git log --all -p | grep -ciE "$A|$B")"
J='ghp_[A-Za-z0-9]{20,}|github_pat_|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|xox[abp]-|sk-[A-Za-z0-9]{20,}|Bearer [A-Za-z0-9._-]{20,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}'
echo "7. motifs de jeton ou de clé, arbre : $(grep -rIE "$J" --exclude-dir=.git . | wc -l) ; deux derniers commits : $(git log -p -2 | grep -cE "$J") ; tout l'historique : $(git log --all -p | grep -cE "$J")"
echo "8. lignes ajoutées par les deux derniers commits qui parlent de mot de passe, secret, token, clé d'API (hors « jeton » de la charte) :"
git log -p -2 | grep -nEi "^\+.*(mot de passe|password|passwd|secret|token|api[_-]?key|apikey|authorization|credential)" | grep -viE "tokens\.json|id-token" | cut -c1-160 | head -10
echo "   (fin de liste)"
echo "9. images suivies : $(git ls-files | grep -ciE '\.(png|jpe?g|gif|webp)$') ; images de l'historique absentes de l'arbre : $(git log --all --name-only --format= | sort -u | grep -Ei '\.(png|jpe?g|gif|webp)$' | while read f; do git ls-files --error-unmatch "$f" >/dev/null 2>&1 || echo x; done | wc -l)"
n=0; t=0
find /home/claude/clone-tir/replica -type f -size +0 > /tmp/lot5_liste.$$
while IFS= read -r f; do t=$((t+1)); h=$(git hash-object "$f" 2>/dev/null)
  if [ -n "$h" ] && git cat-file -e "$h" 2>/dev/null; then n=$((n+1)); echo "    identique : ${f#/home/claude/clone-tir/} = $(git log --all --format= --find-object=$h --name-only | sort -u | tr '\n' ' ')"; fi
done < /tmp/lot5_liste.$$
rm -f /tmp/lot5_liste.$$
echo "10. fichiers du dossier privé comparés par empreinte : $t ; retrouvés à l'identique dans le dépôt (toute l'histoire) : $n (liste ci-dessus)"
echo "11. mentions du dossier privé dans les fichiers publics :"; grep -rInE "replica|appli étudiée" --exclude-dir=.git . | grep -v "BORDER_REPLICATE" | cut -c1-150
echo "12. preuve publiée, ligne sur l'adresse réelle : $(grep -n "adresse réelle" docs/preuve-de-test-1.0.0-beta.2.md | head -2 | cut -c1-120)"
echo "    rapports suivis : $(git ls-files essais | grep -i rapport | tr '\n' ' ')"
