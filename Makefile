.PHONY: inventory gee-submit gee-status gee-public-dataset generalized-benchmark table-licenses simulation cnn-converged water-segmentation-readiness release-assets release-check test privacy all

inventory:
	python -m src.data.build_inventory

gee-submit:
	python -m src.features.gee_submit

gee-status:
	python scripts/gee_task_status.py

gee-public-dataset:
	python -m src.data.publish_gee_features

generalized-benchmark:
	python -m src.data.publish_generalized_benchmark

table-licenses:
	python -m src.data.build_table_licenses

privacy:
	python scripts/privacy_scan.py

simulation:
	python -m src.eval.simulation_study --config config/simulation_study.yaml

cnn-converged:
	python -m src.models.converged_cnn_experiment

water-segmentation-readiness:
	python -m src.eval.water_segmentation_readiness

release-assets:
	python -m src.viz.public_release_assets

release-check:
	bash scripts/release_check.sh

test:
	pytest -q

all:
	bash scripts/run_all.sh

