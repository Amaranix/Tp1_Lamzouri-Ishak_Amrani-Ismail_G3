"""Cohérence des fichiers du pipeline : dvc.yaml, params.yaml et le code doivent se correspondre."""

from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def _charger(nom):
    return yaml.safe_load((RACINE / nom).read_text(encoding="utf-8"))


def test_dvc_yaml_a_deux_etapes_dans_l_ordre():
    stages = _charger("dvc.yaml")["stages"]
    assert list(stages) == ["prepare", "train"]


def test_chaque_etape_declare_son_script_et_ses_sorties():
    stages = _charger("dvc.yaml")["stages"]
    assert "src/prepare.py" in stages["prepare"]["deps"]
    assert "src/train.py" in stages["train"]["deps"]
    assert "data/prepared" in stages["prepare"]["outs"]
    assert "models/sentiment.joblib" in stages["train"]["outs"]
    assert "models/metrics.json" in [list(m)[0] for m in stages["train"]["metrics"]]


def test_parametres_declares_existent_dans_params_yaml():
    params = _charger("params.yaml")
    stages = _charger("dvc.yaml")["stages"]
    for etape in stages.values():
        for cle in etape.get("params", []):
            section, nom = cle.split(".")
            assert nom in params[section], f"{cle} absent de params.yaml"


def test_seuil_de_promotion_entre_zero_et_un():
    seuil = _charger("params.yaml")["promote"]["min_f1"]
    assert 0.0 < seuil <= 1.0


def test_scripts_references_existent():
    for script in ["src/make_demo.py", "src/prepare.py", "src/train.py", "src/promote.py", "src/predict.py"]:
        assert (RACINE / script).is_file(), script


def test_mlproject_default_coherent_avec_params():
    mlproject = _charger("MLproject")
    defaut = mlproject["entry_points"]["train"]["parameters"]["ngram_max"]["default"]
    assert defaut == _charger("params.yaml")["train"]["ngram_max"]


def test_python_env_reprend_les_dependances_de_requirements():
    env = _charger("python_env.yaml")
    deps = {d for d in env["dependencies"] if isinstance(d, str)}
    lignes = (RACINE / "requirements.txt").read_text(encoding="utf-8").splitlines()
    # pytest n'est utile que pour les tests, pas pour l'exécution du projet.
    attendues = {ligne.strip() for ligne in lignes if ligne.strip() and not ligne.strip().startswith("pytest")}
    assert attendues == deps


def test_mlproject_a_un_point_d_entree_promote():
    """Exercice bonus : `mlflow run . -e promote` lance le script de promotion."""
    commande = _charger("MLproject")["entry_points"]["promote"]["command"]
    assert commande == "python src/promote.py"
