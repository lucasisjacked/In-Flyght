"""Build data/neurons.parquet: one row per neuron in Shiu et al.'s v783 model.

Columns
-------
root_id         FlyWire v783 root ID
model_index     row index used by Shiu's model (order of Completeness_783.csv)
model_sign      sign Shiu's model gives this neuron's outgoing synapses
                (+1 excitatory, -1 inhibitory), read from the 'Excitatory'
                column of Connectivity_783.parquet. <NA> if the neuron has no
                outgoing connections in the model.
n_out_syn       total outgoing synapses in the model connectivity
n_in_syn        total incoming synapses in the model connectivity
flow, super_class, cell_class, cell_sub_class, cell_type, hemibrain_type,
side, top_nt, top_nt_conf, known_nt
                copied from the FlyWire annotations (Supplemental_file1,
                pinned version in scripts/get_data.sh). <NA> if the neuron
                isn't in the annotations.
in_annotations  True if the root ID appears in the annotations file
sign_matches_top_nt
                whether model_sign agrees with the annotations' top_nt
                (acetylcholine -> +1, gaba/glutamate -> -1). <NA> for other
                transmitters or missing values. Shiu's signs came from an
                earlier neurotransmitter prediction, so some disagree.

Run with: python3 src/build_neuron_table.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SHIU = DATA / "Drosophila_brain_model"
ANNOT = DATA / "flywire_annotations" / "supplemental_files" / "Supplemental_file1_neuron_annotations.tsv"
OUT = DATA / "neurons.parquet"

ANNOT_COLS = [
    "root_id", "flow", "super_class", "cell_class", "cell_sub_class",
    "cell_type", "hemibrain_type", "side", "top_nt", "top_nt_conf", "known_nt",
]


def main() -> None:
    comp = pd.read_csv(SHIU / "Completeness_783.csv", index_col=0)
    con = pd.read_parquet(
        SHIU / "Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity", "Excitatory"],
    )

    n = len(comp)
    df = pd.DataFrame({"root_id": comp.index.values.astype("int64"),
                       "model_index": np.arange(n, dtype="int64")})

    # Shiu's sign is per presynaptic neuron; check that it really is constant.
    sign_range = con.groupby("Presynaptic_Index")["Excitatory"].agg(["min", "max"])
    if (sign_range["min"] != sign_range["max"]).any():
        raise ValueError("a presynaptic neuron has mixed signs in Connectivity_783")
    df["model_sign"] = df["model_index"].map(sign_range["min"]).astype("Int8")

    df["n_out_syn"] = np.bincount(con["Presynaptic_Index"], weights=con["Connectivity"], minlength=n).astype("int64")
    df["n_in_syn"] = np.bincount(con["Postsynaptic_Index"], weights=con["Connectivity"], minlength=n).astype("int64")

    ann = pd.read_csv(ANNOT, sep="\t", usecols=ANNOT_COLS, low_memory=False)
    if ann["root_id"].duplicated().any():
        raise ValueError("duplicate root_id in annotations")
    df = df.merge(ann, on="root_id", how="left", validate="one_to_one")
    df["in_annotations"] = df["root_id"].isin(ann["root_id"])

    nt_sign = df["top_nt"].map({"acetylcholine": 1, "gaba": -1, "glutamate": -1})
    match = pd.Series(pd.NA, index=df.index, dtype="boolean")
    ok = nt_sign.notna() & df["model_sign"].notna()
    match[ok] = nt_sign[ok].astype(int).values == df.loc[ok, "model_sign"].astype(int).values
    df["sign_matches_top_nt"] = match

    for col in ["flow", "super_class", "cell_class", "cell_sub_class", "cell_type",
                "hemibrain_type", "side", "top_nt", "known_nt"]:
        df[col] = df[col].astype("string")

    assert df["model_index"].is_unique and df["root_id"].is_unique
    assert len(df) == n
    df.to_parquet(OUT, index=False)

    print(f"wrote {OUT} with {len(df):,} neurons")
    print(f"  in annotations: {int(df['in_annotations'].sum()):,}")
    print(f"  no outgoing connections in model: {int(df['model_sign'].isna().sum()):,}")
    print(f"  model sign agrees with top_nt (ACh/GABA/Glu only): "
          f"{int(df['sign_matches_top_nt'].sum()):,} of {int(df['sign_matches_top_nt'].notna().sum()):,}")


if __name__ == "__main__":
    main()
