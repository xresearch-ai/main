PAIR_IDS = ["compound_id", "target_id"]
COMPOUND_FEATURES = [
    "molecular_weight",
    "logp",
    "tpsa",
    "h_bond_donors",
    "h_bond_acceptors",
    "rotatable_bonds",
    "aromatic_rings",
]
PROTEIN_FEATURES = ["n_go_functions", "n_go_processes", "n_pathways"]
NUMERIC_FEATURES = COMPOUND_FEATURES + PROTEIN_FEATURES
ADDITIVE = "Все числа"
CROSSED = "Числа + произведения"
FEATURE_SETS = {
    "Только молекула": COMPOUND_FEATURES,
    "Только мишень": PROTEIN_FEATURES,
    ADDITIVE: NUMERIC_FEATURES,
    CROSSED: NUMERIC_FEATURES,
}
