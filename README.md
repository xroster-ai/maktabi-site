# maktabi.org

Site public de **Maktabi**, logiciel de gestion de cabinet installé chez le client (avocats ; Maktabi Santé en préparation).

- Pages statiques (HTML, CSS, un petit script pour la langue FR/AR). Aucune dépendance, aucun traceur, aucun cookie.
- Polices servies par le site : Inter et Noto Kufi Arabic (SIL Open Font License 1.1, voir `assets/fonts/`).
- Publié par GitHub Pages sur `maktabi.org` (fichier `CNAME`), DNS chez Cloudflare.
- Les installateurs sont publiés dans [xroster-ai/maktabi-releases](https://github.com/xroster-ai/maktabi-releases/releases).

## Prix et lien d'achat

Le prix, le nombre d'ordinateurs inclus, le prix d'un ordinateur supplémentaire et le lien de paiement Stripe sont
écrits **à un seul endroit** : le bloc `OFFER` en haut de `assets/site.js`. Sans lien (`buyUrl: ""`) le bouton
devient « Demander un devis » (e-mail) ; avec `price: null` la page affiche « Prix communiqué sur demande »
(c'est aussi ce que voit un navigateur sans JavaScript). Le lien s'ouvre dans le même onglet ; aucun script
Stripe ni cookie sur ce site.

## Captures d'écran

`assets/screens/` : produites par `tools/screenshots/refresh.sh` (voir `tools/screenshots/README.md`).
