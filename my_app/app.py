import streamlit as st
import pulp
import pandas as pd

# =====================================
# FORMAT TR
# =====================================
def format_tr(x):
    return f"{int(round(x)):,}".replace(",", ".")

# =====================================
# PAGE
# =====================================
st.set_page_config(layout="wide")
st.title("📊 Production Planning Dashboard")

# =====================================
# SIDEBAR
# =====================================
st.sidebar.header("⚙️ Settings")

num_factories = st.sidebar.slider(
    "Number of Factories",
    1,
    5,
    2
)

factories = []

capacityN = {}
capacityF = {}

costN = {}
costF = {}

stock = {}

# DEFAULT VALUES
default_regular_cap = [510, 1232]
default_overtime_cap = [400, 966]

default_regular_cost = [6600, 8300]
default_overtime_cost = [9900, 12450]

default_stock = [75, 100]

default_names = ["Beylikdüzü", "Kırklareli"]

for i in range(num_factories):

    name = st.sidebar.text_input(
        f"Factory {i+1} Name",
        default_names[i]
    )

    factories.append(name)

    capacityN[name] = st.sidebar.number_input(
        f"{name} Regular Capacity (ton/ay)",
        min_value=0,
        value=default_regular_cap[i],
        step=1,
        format="%d"
    )

    capacityF[name] = st.sidebar.number_input(
        f"{name} Overtime Capacity (ton/ay)",
        min_value=0,
        value=default_overtime_cap[i],
        step=1,
        format="%d"
    )

    costN[name] = st.sidebar.number_input(
        f"{name} Regular Cost (TL/saat)",
        min_value=0,
        value=default_regular_cost[i],
        step=1,
        format="%d"
    )

    costF[name] = st.sidebar.number_input(
        f"{name} Overtime Cost (TL/saat)",
        min_value=0,
        value=default_overtime_cost[i],
        step=1,
        format="%d"
    )

    stock[name] = st.sidebar.number_input(
        f"{name} Initial Stock",
        min_value=0,
        value=default_stock[i],
        step=1,
        format="%d"
    )

# =====================================
# SUBCONTRACT
# =====================================
subcontract_cost = st.sidebar.number_input(
    "Subcontract Cost (TL/saat)",
    min_value=0,
    value=15000,
    step=1,
    format="%d"
)

subcontract_capacity = st.sidebar.number_input(
    "Subcontract Capacity (ton/ay)",
    min_value=0,
    value=0,
    step=1,
    format="%d"
)

# =====================================
# PARAMETERS
# =====================================
scrap = st.sidebar.number_input(
    "Scrap Rate",
    0.0,
    1.0,
    0.05
)

infl = st.sidebar.number_input(
    "Inflation Rate",
    0.0,
    1.0,
    0.02
)

# =====================================
# DATA
# =====================================
months = [
    "Jan","Feb","Mar","Apr",
    "May","Jun","Jul","Aug",
    "Sep","Oct","Nov","Dec"
]

demand = [
    1500,1578,1670,1358,
    1587,1581,1854,3607,
    2066,1710,1686,1794
]

# =====================================
# STAGE 1
# =====================================
model1 = pulp.LpProblem(
    "Maximize_Sales",
    pulp.LpMaximize
)

xN1 = pulp.LpVariable.dicts(
    "Regular",
    (factories, range(12)),
    lowBound=0
)

xF1 = pulp.LpVariable.dicts(
    "Overtime",
    (factories, range(12)),
    lowBound=0
)

xS1 = pulp.LpVariable.dicts(
    "Stock",
    factories,
    lowBound=0
)

sold1 = pulp.LpVariable.dicts(
    "Sold",
    range(12),
    lowBound=0
)

# OBJECTIVE
model1 += pulp.lpSum(
    sold1[t]
    for t in range(12)
)

# CONSTRAINTS
for t in range(12):

    gross = demand[t] / (1 - scrap)

    if t == 0:

        model1 += (

            pulp.lpSum(
                xN1[i][t] + xF1[i][t]
                for i in factories
            )

            +

            pulp.lpSum(
                xS1[i]
                for i in factories
            )

            >= sold1[t]

        )

    else:

        model1 += (

            pulp.lpSum(
                xN1[i][t] + xF1[i][t]
                for i in factories
            )

            >= sold1[t]

        )

    model1 += sold1[t] <= gross

# CAPACITY
for i in factories:

    for t in range(12):

        model1 += xN1[i][t] <= capacityN[i]
        model1 += xF1[i][t] <= capacityF[i]

# STOCK
for i in factories:

    model1 += xS1[i] <= stock[i]

# SOLVE
model1.solve()

sold_fix = {}

for t in range(12):

    sold_fix[t] = sold1[t].varValue

# =====================================
# STAGE 2
# =====================================
model2 = pulp.LpProblem(
    "Minimize_Cost",
    pulp.LpMinimize
)

xN2 = pulp.LpVariable.dicts(
    "Regular2",
    (factories, range(12)),
    lowBound=0
)

xF2 = pulp.LpVariable.dicts(
    "Overtime2",
    (factories, range(12)),
    lowBound=0
)

xS2 = pulp.LpVariable.dicts(
    "Stock2",
    factories,
    lowBound=0
)

sold2 = pulp.LpVariable.dicts(
    "Sold2",
    range(12),
    lowBound=0
)

# OBJECTIVE
model2 += pulp.lpSum(

    (

        pulp.lpSum(

            costN[i] *
            ((1 + infl) ** t) *
            xN2[i][t]

            +

            costF[i] *
            ((1 + infl) ** t) *
            xF2[i][t]

            for i in factories

        )

        +

        (

            pulp.lpSum(
                costN[i] * xS2[i]
                for i in factories
            )

            if t == 0 else 0

        )

    )

    for t in range(12)

)

# CONSTRAINTS
for t in range(12):

    if t == 0:

        model2 += (

            pulp.lpSum(
                xN2[i][t] + xF2[i][t]
                for i in factories
            )

            +

            pulp.lpSum(
                xS2[i]
                for i in factories
            )

            >= sold_fix[t]

        )

    else:

        model2 += (

            pulp.lpSum(
                xN2[i][t] + xF2[i][t]
                for i in factories
            )

            >= sold_fix[t]

        )

    model2 += sold2[t] == sold_fix[t]

# CAPACITY
for i in factories:

    for t in range(12):

        model2 += xN2[i][t] <= capacityN[i]
        model2 += xF2[i][t] <= capacityF[i]

# STOCK
for i in factories:

    model2 += xS2[i] <= stock[i]

# SOLVE
model2.solve()

# =====================================
# OUTPUT
# =====================================
st.success("✅ Solution Ready")

data = []

for t in range(12):

    prod = sum(

        xN2[i][t].varValue +
        xF2[i][t].varValue

        for i in factories

    )

    if t == 0:

        prod += sum(
            xS2[i].varValue
            for i in factories
        )

    cost = sum(

        costN[i] *
        ((1 + infl) ** t) *
        xN2[i][t].varValue

        +

        costF[i] *
        ((1 + infl) ** t) *
        xF2[i][t].varValue

        for i in factories

    )

    if t == 0:

        cost += sum(
            costN[i] * xS2[i].varValue
            for i in factories
        )

    data.append({

        "Month": months[t],

        "Demand": format_tr(demand[t]),

        "Production": format_tr(prod),

        "Sold": format_tr(sold2[t].varValue),

        "Cost": format_tr(cost)

    })

df = pd.DataFrame(data)

# =====================================
# TABLE
# =====================================
st.subheader("📋 Production Table")
st.table(df)

# =====================================
# STOCK
# =====================================
st.subheader("🏭 Initial Stocks Used")

for i in factories:

    st.write(
        f"{i}: {format_tr(xS2[i].varValue or 0)}"
    )

# =====================================
# PARAMETERS
# =====================================
st.subheader("⚙️ Parameters")

st.write(
    f"Scrap Rate: %{scrap * 100:.0f}"
)

st.write(
    f"Inflation Rate: %{infl * 100:.0f}"
)

st.write(
    f"Subcontract Cost: {format_tr(subcontract_cost)} TL/saat"
)

st.write(
    f"Subcontract Capacity: {format_tr(subcontract_capacity)} ton/ay"
)

# =====================================
# TOTAL COST
# =====================================
st.subheader("💰 Total Cost")

st.success(
    f"{format_tr(pulp.value(model2.objective))} TL"
)