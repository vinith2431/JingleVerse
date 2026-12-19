.RECIPEPREFIX := >

.PHONY: build-ApiFunction

PLATFORM_FILES := club.py festival.py hub.py app.py \
    auth.py \
    domain_port.py \
    invites.py \
    repository.py \
    rooms.py \
    schemas.py \
    generation_service.py

build-ApiFunction:
> test -n "$(ARTIFACTS_DIR)"
> test -f domain/__init__.py
> test -f domain/adapter.py
> test -f domain/provider.py
> test -f domain/catalog.py
> test -f domain/catalog.json
> mkdir -p "$(ARTIFACTS_DIR)"
> python -m pip install $(if $(wildcard wheelhouse/*.whl),--no-index --find-links=wheelhouse,--timeout 300 --retries 10) --disable-pip-version-check --no-compile -r requirements.txt -t "$(ARTIFACTS_DIR)"
> cp $(PLATFORM_FILES) "$(ARTIFACTS_DIR)/"
> find domain -type f \( -name '*.py' -o -name '*.json' \) ! -name 'test_*.py' ! -path '*/tests/*' ! -path '*/__pycache__/*' -exec cp --parents -t "$(ARTIFACTS_DIR)" {} +
> echo "Production Lambda package created."

