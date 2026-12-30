# Third-party components

- Django and its Python dependencies are pinned in `requirements.txt`.
  Django is BSD-3-Clause, as are asgiref and sqlparse.
- pytest is MIT. Its pinned dependencies include iniconfig, packaging, pluggy
  and Pygments. Consult their distributed licence files for full terms.
- IBM Plex Sans 2.0.0 and IBM Plex Mono 2.5.0 were obtained from the
  `@ibm/plex-sans` and `@ibm/plex-mono` npm packages. The fonts are distributed
  under the SIL Open Font License. Copies are in `core/static/core/fonts/`.
- Compose uses the nginx Alpine image. The application image uses Python slim.
  Image licence notices are distributed with those images.

The final security milestone includes a full dependency and licence review.
