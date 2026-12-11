PY ?= .venv/bin/python
CHAR ?= assets/characters/CesiumMan.glb
ANIM ?=
NAME ?= shot

setup:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Image fixe rapide pour valider cadrage/lumière
draft:
	$(PY) pipeline/render.py --character $(CHAR) $(if $(ANIM),--anim $(ANIM)) --preset draft --still mid --name $(NAME)_draft
	$(PY) pipeline/qa.py out/$(NAME)_draft

# Animation complète basse qualité pour valider le mouvement
review:
	$(PY) pipeline/render.py --character $(CHAR) $(if $(ANIM),--anim $(ANIM)) --preset review --name $(NAME)_review
	$(PY) pipeline/qa.py out/$(NAME)_review

# Rendu final (Cycles, 4K, denoise, motion blur)
final:
	$(PY) pipeline/render.py --character $(CHAR) $(if $(ANIM),--anim $(ANIM)) --preset final --name $(NAME)_final
	$(PY) pipeline/qa.py out/$(NAME)_final

# Aperçu navigateur (glTF + animations)
viewer:
	python3 -m http.server 8000

.PHONY: setup draft review final viewer
