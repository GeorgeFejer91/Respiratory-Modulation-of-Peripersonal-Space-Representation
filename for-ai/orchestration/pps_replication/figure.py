"""Render the audited, descriptive Study 5 response contrasts."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import FULL_OUTPUT


def forest(axis, values, category, labels, color, marker):
    values = values.set_index(category).loc[list(labels)]
    y = list(range(len(values)))
    axis.errorbar(values["mean"], y,
                  xerr=[values["mean"]-values.ci_low, values.ci_high-values["mean"]],
                  color=color, marker=marker, linestyle="none", capsize=3, markersize=6, linewidth=1.6)
    axis.set_yticks(y,labels.values())
    axis.set_ylim(len(values)-.53,-.47)
    axis.set_xlim(-38,38)
    axis.set_xticks(range(-30,31,10))
    axis.tick_params(axis="y",length=0,pad=7)
    axis.axvline(0,color="#42464B",linewidth=1,linestyle="--",zorder=0)
    axis.grid(axis="x",color="#dfe4ea",linewidth=.7,zorder=0)
    axis.spines[["right","top","left"]].set_visible(False)


def render(output):
    data = pd.read_csv(output/"responses/linked_cluster_contrasts.csv")
    with plt.rc_context({"font.size": 10.5, "axes.titlesize": 12, "axes.labelsize": 10, "axes.spines.top": False}):
        fig, axes = plt.subplots(3,1,figsize=(8.5,6.1),height_ratios=[1,1,.76],layout="constrained")
        fig.get_layout_engine().set(w_pad=.12, h_pad=.11)
        fig.suptitle("Study 5 · Response and trajectory effects",x=.025,ha="left",fontweight="bold",fontsize=19)
        a = data[(data.effect=="Grand mean") & (data.metric=="near_minus_far_benefit_ms")]
        forest(axes[0],a,"reference",{"pooled":"Pooled tactile-only",
                                     "nominal_matched":"Same nominal probe label",
                                     "offset_500_exact":"500 ms offset · two matched probes"},"#0072B2","o")
        axes[0].set_title("A   Tactile-only comparator and the trajectory contrast",loc="left")
        axes[0].set_xlabel("Near minus far benefit (ms)")
        b = data[(data.effect=="Phase") & data.metric.isin(["mean_latency_ms","mean_benefit_ms"])
                 & data.reference.isin(["raw_AT","raw_Baseline","pooled"])].copy()
        match = b.reference.eq("pooled")
        b.loc[match,["mean","ci_low","ci_high"]] = -b.loc[match,["mean","ci_high","ci_low"]].to_numpy()
        forest(axes[1],b,"reference",{"raw_AT":"Raw audio–tactile latency","raw_Baseline":"Tactile-only latency",
                                     "pooled":"Audio–tactile minus baseline"},"#96410C","s")
        axes[1].set_title("B   Scheduled post-inhalation vs post-exhalation holds",loc="left")
        axes[1].set_xlabel("Inhalation-hold minus exhalation-hold latency (ms)")
        c=data[(data.reference=="pooled") & (data.effect=="Condition × Phase")]
        forest(axes[2],c,"metric",{"mean_benefit_ms":"Overall benefit",
                                   "near_minus_far_benefit_ms":"Near-minus-far benefit"},"#087A60","D")
        axes[2].set_title("C   Does Viscereality change the phase effect?",loc="left")
        axes[2].set_xlabel("Difference of phase differences in benefit (ms)")
        fig.supxlabel("Pointwise 95% cluster intervals · 42 records, 41 recording clusters · benefit = Baseline − audio–tactile",
                      x=.025,ha="left",fontsize=9.0)
        for kind in ("png","pdf"):
            fig.savefig(output/f"response_evidence.{kind}",dpi=180)
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FULL_OUTPUT)
    render(parser.parse_args().output)
