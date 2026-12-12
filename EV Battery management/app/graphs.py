import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import os


GRAPH_FOLDER = os.path.join(
    os.path.dirname(__file__),
    "static",
    "graphs"
)

os.makedirs(GRAPH_FOLDER, exist_ok=True)


def create_admin_status_graph(data):

    labels = []
    values = []

    for row in data:
        labels.append(row["status"].replace("_", " ").title())
        values.append(row["count"])

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        labels,
        values,
        width=0.55
    )

    plt.title(
        "Battery Status Distribution",
        fontsize=16,
        fontweight="bold",
        pad=15
    )

    plt.xlabel(
        "Battery Status",
        fontsize=11
    )

    plt.ylabel(
        "Number of Batteries",
        fontsize=11
    )

    plt.xticks(
        fontsize=10
    )

    plt.yticks(
        fontsize=10
    )

    # Add values above bars
    for bar, value in zip(bars, values):

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            str(value),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold"
        )

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    path = os.path.join(
        GRAPH_FOLDER,
        "admin_status.png"
    )

    plt.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()


def create_admin_soh_graph(data):

    # Define desired order
    order = [
        "90-100%",
        "80-89%",
        "70-79%",
        "Below 70%"
    ]

    data_dict = {}

    for row in data:
        data_dict[row["soh_range"]] = row["count"]

    labels = []
    values = []

    for label in order:

        labels.append(label)

        values.append(
            data_dict.get(label, 0)
        )

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        labels,
        values,
        width=0.55
    )

    plt.title(
        "Battery SOH Distribution",
        fontsize=16,
        fontweight="bold",
        pad=15
    )

    plt.xlabel(
        "State of Health",
        fontsize=11
    )

    plt.ylabel(
        "Number of Batteries",
        fontsize=11
    )

    plt.xticks(
        fontsize=10
    )

    plt.yticks(
        fontsize=10
    )

    # Add values above bars
    for bar, value in zip(bars, values):

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            str(value),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold"
        )

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    path = os.path.join(
        GRAPH_FOLDER,
        "admin_soh.png"
    )

    plt.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()





def create_user_soh_graph(data):

    labels = []
    values = []

    for row in data:
        labels.append(row["serial_number"])
        values.append(float(row["current_soh"]))

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        labels,
        values,
        width=0.55
    )

    plt.title(
        "My Batteries - State of Health",
        fontsize=16,
        fontweight="bold",
        pad=15
    )

    plt.xlabel(
        "Battery",
        fontsize=11
    )

    plt.ylabel(
        "SOH (%)",
        fontsize=11
    )

    plt.xticks(
        rotation=45,
        fontsize=9
    )

    plt.yticks(
        fontsize=10
    )

    # SOH is measured from 0 to 100%
    plt.ylim(0, 100)

    # Add values above bars
    for bar, value in zip(bars, values):

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold"
        )

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    path = os.path.join(
        GRAPH_FOLDER,
        "user_soh.png"
    )

    plt.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()


def create_user_soc_graph(data):

    labels = []
    values = []

    for row in data:
        labels.append(row["serial_number"])
        values.append(float(row["current_soc"]))

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        labels,
        values,
        width=0.55
    )

    plt.title(
        "My Batteries - State of Charge",
        fontsize=16,
        fontweight="bold",
        pad=15
    )

    plt.xlabel(
        "Battery",
        fontsize=11
    )

    plt.ylabel(
        "SOC (%)",
        fontsize=11
    )

    plt.xticks(
        rotation=45,
        fontsize=9
    )

    plt.yticks(
        fontsize=10
    )

    # SOC is measured from 0 to 100%
    plt.ylim(0, 100)

    # Add values above bars
    for bar, value in zip(bars, values):

        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold"
        )

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    path = os.path.join(
        GRAPH_FOLDER,
        "user_soc.png"
    )

    plt.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()