let expenses = JSON.parse(localStorage.getItem("expenses")) || [];

function saveData() {
    localStorage.setItem("expenses", JSON.stringify(expenses));
}

function addExpense() {
    let amount = document.getElementById("amount").value;
    let category = document.getElementById("category").value;

    if (amount === "" || category === "") {
        alert("Enter amount and category");
        return;
    }

    let dateTime = new Date().toLocaleString();

    expenses.push({
        amount: amount,
        category: category,
        date: dateTime
    });

    saveData();
    showExpenses();
    updateFilter();
    showMonthly();

    document.getElementById("amount").value = "";
    document.getElementById("category").value = "";
}

function showExpenses() {
    let list = document.getElementById("list");
    let total = 0;
    list.innerHTML = "";

    let filter = document.getElementById("filter").value;

    for (let i = 0; i < expenses.length; i++) {

        if (filter !== "all" && expenses[i].category !== filter) continue;

        total += Number(expenses[i].amount);

        let li = document.createElement("li");
        li.className = "border-b py-1";

        li.innerHTML =
            expenses[i].category + " - ₹" + expenses[i].amount +
            "<br><small>" + expenses[i].date + "</small>" +
            `<br>
             <button onclick="editExpense(${i})" class="text-blue-600 text-sm">Edit</button>
             <button onclick="deleteExpense(${i})" class="text-red-600 text-sm ml-2">Delete</button>`;

        list.appendChild(li);
    }

    document.getElementById("total").innerText = total;
}

function updateFilter() {
    let select = document.getElementById("filter");
    select.innerHTML = '<option value="all">All Categories</option>';

    let cats = [];

    for (let i = 0; i < expenses.length; i++) {
        if (!cats.includes(expenses[i].category)) {
            cats.push(expenses[i].category);
        }
    }

    for (let i = 0; i < cats.length; i++) {
        let opt = document.createElement("option");
        opt.value = cats[i];
        opt.innerText = cats[i];
        select.appendChild(opt);
    }
}

function showMonthly() {
    let report = {};

    for (let i = 0; i < expenses.length; i++) {
        let d = new Date(expenses[i].date);
        let key = (d.getMonth() + 1) + "-" + d.getFullYear();

        if (report[key] === undefined) report[key] = 0;
        report[key] += Number(expenses[i].amount);
    }

    let ul = document.getElementById("monthly");
    ul.innerHTML = "";

    for (let m in report) {
        let li = document.createElement("li");
        li.innerText = m + " : ₹" + report[m];
        ul.appendChild(li);
    }
}

function exportCSV() {
    let csv = "Category,Amount,Date\n";

    for (let i = 0; i < expenses.length; i++) {
        csv += expenses[i].category + "," +
            expenses[i].amount + "," +
            expenses[i].date + "\n";
    }

    let blob = new Blob([csv], { type: "text/csv" });
    let url = URL.createObjectURL(blob);

    let a = document.createElement("a");
    a.href = url;
    a.download = "expenses.csv";
    a.click();
}

// =========================
// Edit & Delete
// =========================

function deleteExpense(index) {
    if (confirm("Delete this expense?")) {
        expenses.splice(index, 1);
        saveData();
        updateFilter();
        showExpenses();
        showMonthly();
    }
}

function editExpense(index) {
    let newAmount = prompt("Enter new amount:", expenses[index].amount);
    let newCategory = prompt("Enter new category:", expenses[index].category);

    if (newAmount && newCategory) {
        expenses[index].amount = newAmount;
        expenses[index].category = newCategory;

        saveData();
        updateFilter();
        showExpenses();
        showMonthly();
    }
}

// =========================
// Email Monthly Report ✅
// =========================

function sendMonthlyEmail() {

    let reportText = "Monthly Expense Report\n\n";
    let report = {};

    for (let i = 0; i < expenses.length; i++) {
        let d = new Date(expenses[i].date);
        let key = (d.getMonth() + 1) + "-" + d.getFullYear();

        if (!report[key]) report[key] = 0;
        report[key] += Number(expenses[i].amount);
    }

    for (let month in report) {
        reportText += month + " : ₹" + report[month] + "\n";
    }

    let subject = encodeURIComponent("My Monthly Expense Report");
    let body = encodeURIComponent(reportText);

    window.location.href = `mailto:?subject=${subject}&body=${body}`;
}

// Initial Load
updateFilter();
showExpenses();
showMonthly();
