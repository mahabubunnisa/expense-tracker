console.log("JS Loaded"); // debug check

let expenses = JSON.parse(localStorage.getItem("expenses")) || [];

function saveData() {
  localStorage.setItem("expenses", JSON.stringify(expenses));
}

function addExpense() {
  let amount = document.getElementById("amount").value;
  let category = document.getElementById("category").value;

  if (!amount || !category) {
    alert("Enter amount and category");
    return;
  }

  expenses.push({ amount, category });

  saveData();
  updateFilter();
  showExpenses();

  document.getElementById("amount").value = "";
  document.getElementById("category").value = "";
}

function showExpenses() {
  let list = document.getElementById("list");
  let total = 0;
  list.innerHTML = "";

  let filter = document.getElementById("filter").value;

  expenses.forEach((exp, index) => {

    if (filter !== "all" && exp.category !== filter) return;

    total += Number(exp.amount);

    let li = document.createElement("li");
    li.className = "border p-2 mb-2 rounded";

    li.innerHTML = `
            ${exp.category} - ₹${exp.amount}
            <br>
            <button onclick="editExpense(${index})" class="text-blue-600">Edit</button>
            <button onclick="deleteExpense(${index})" class="text-red-600 ml-2">Delete</button>
        `;

    list.appendChild(li);
  });

  document.getElementById("total").innerText = total;
}

function updateFilter() {
  let select = document.getElementById("filter");
  select.innerHTML = `<option value="all">All Categories</option>`;

  let categories = [...new Set(expenses.map(e => e.category))];

  categories.forEach(cat => {
    let opt = document.createElement("option");
    opt.value = cat;
    opt.textContent = cat;
    select.appendChild(opt);
  });
}

function deleteExpense(index) {
  expenses.splice(index, 1);
  saveData();
  updateFilter();
  showExpenses();
}

function editExpense(index) {
  let newAmount = prompt("Enter new amount", expenses[index].amount);
  let newCategory = prompt("Enter new category", expenses[index].category);

  if (newAmount && newCategory) {
    expenses[index].amount = newAmount;
    expenses[index].category = newCategory;

    saveData();
    updateFilter();
    showExpenses();
  }
}

/* Button click fix */
document.getElementById("addBtn").addEventListener("click", addExpense);
document.getElementById("filter").addEventListener("change", showExpenses);

/* Initial load */
updateFilter();
showExpenses();
