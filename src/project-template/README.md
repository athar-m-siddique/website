# Ajouter un projet

1. Dupliquer ce dossier dans `src/projects/` avec un nom court en minuscules.
2. Modifier `project.json` : titre, résumé, domaine, période, stack, indicateurs et statut `featured`.
3. Rédiger le contenu technique dans `description.md`.
4. Ajouter une couverture horizontale 16:9 (1200 × 675 px minimum) dans `media/cover.webp`, puis renseigner `coverImage` et son texte `alt` dans `project.json`.
5. Ajouter des images complémentaires au même format dans `media/` et les déclarer dans `gallery` avec un texte `alt` pour chacune. WebP est recommandé ; JPEG et PNG sont aussi acceptés.
   ```json
   "coverImage": {"file": "media/cover.webp", "alt": "Prototype du robot sur le banc d'essai"},
   "gallery": [
     {"file": "media/galerie-01.webp", "alt": "Détail du mécanisme de battement"}
   ]
   ```
6. Exécuter `python scripts/build.py`.

Les descriptions acceptent les titres, paragraphes, listes, le gras, l’italique, le code, les liens `[Nom](https://www.linkedin.com/in/...)` et les images `![Texte alternatif](media/photo.webp)`. Les images Markdown doivent être locales au projet ; elles sont copiées automatiquement dans `dist/`.
