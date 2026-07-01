// Everything goes through the gateway - the frontend never talks to
// recipe-service or planner-service directly. That's the whole point of
// having a single entry point: this file only needs to know one URL.
const GATEWAY_URL = "http://localhost:8000";

const DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];

let recipes = [];
let currentPlan = { days: {} };

function currentWeekId() {
  return document.getElementById("week-id").value.trim();
}

async function loadRecipes() {
  const res = await fetch(`${GATEWAY_URL}/recipes`);
  recipes = await res.json();
  renderRecipeList();
  renderPlannerTable();
}

function renderRecipeList() {
  const list = document.getElementById("recipe-list");
  list.innerHTML = "";
  for (const recipe of recipes) {
    const li = document.createElement("li");
    li.textContent = `#${recipe.id} ${recipe.title} (serves ${recipe.servings}) - ${recipe.ingredients.length} ingredients`;
    list.appendChild(li);
  }
}

function parseIngredients(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [name, quantity, unit] = line.split(",").map((p) => p.trim());
      return { name, quantity: parseFloat(quantity), unit };
    });
}

function parseSteps(text) {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

async function createRecipe(event) {
  event.preventDefault();
  const body = {
    title: document.getElementById("recipe-title").value,
    servings: parseInt(document.getElementById("recipe-servings").value, 10),
    ingredients: parseIngredients(document.getElementById("recipe-ingredients").value),
    steps: parseSteps(document.getElementById("recipe-steps").value),
    tags: document
      .getElementById("recipe-tags")
      .value.split(",")
      .map((t) => t.trim())
      .filter(Boolean),
  };

  const res = await fetch(`${GATEWAY_URL}/recipes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    alert(`Failed to create recipe: ${await res.text()}`);
    return;
  }

  document.getElementById("recipe-form").reset();
  document.getElementById("recipe-servings").value = "1";
  await loadRecipes();
}

function renderPlannerTable() {
  const body = document.getElementById("planner-body");
  body.innerHTML = "";

  for (const day of DAYS) {
    const assignedIds = currentPlan.days[day] || [];
    const assignedTitles = assignedIds
      .map((id) => recipes.find((r) => r.id === id)?.title || `#${id}`)
      .join(", ") || "(none)";

    const row = document.createElement("tr");

    const dayCell = document.createElement("td");
    dayCell.textContent = day;

    const assignedCell = document.createElement("td");
    assignedCell.textContent = assignedTitles;

    const assignCell = document.createElement("td");
    const select = document.createElement("select");
    select.multiple = true;
    select.size = Math.min(recipes.length || 1, 4);
    for (const recipe of recipes) {
      const option = document.createElement("option");
      option.value = recipe.id;
      option.textContent = recipe.title;
      option.selected = assignedIds.includes(recipe.id);
      select.appendChild(option);
    }
    const assignButton = document.createElement("button");
    assignButton.textContent = "Assign";
    assignButton.onclick = () => assignDay(day, select);

    assignCell.appendChild(select);
    assignCell.appendChild(assignButton);

    row.appendChild(dayCell);
    row.appendChild(assignedCell);
    row.appendChild(assignCell);
    body.appendChild(row);
  }
}

async function assignDay(day, select) {
  const recipeIds = Array.from(select.selectedOptions).map((o) => parseInt(o.value, 10));
  const weekId = currentWeekId();

  const res = await fetch(`${GATEWAY_URL}/plans/${weekId}/days/${day}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ recipe_ids: recipeIds }),
  });

  if (!res.ok) {
    alert(`Failed to assign day: ${await res.text()}`);
    return;
  }

  currentPlan = await res.json();
  renderPlannerTable();
}

async function loadPlan() {
  const weekId = currentWeekId();
  const res = await fetch(`${GATEWAY_URL}/plans/${weekId}`);
  currentPlan = await res.json();
  renderPlannerTable();
}

async function loadShoppingList() {
  const weekId = currentWeekId();
  const list = document.getElementById("shopping-list");
  const res = await fetch(`${GATEWAY_URL}/plans/${weekId}/shopping-list`);

  if (res.status === 404) {
    list.innerHTML = "<li>No shopping list yet - assign a recipe to a day first.</li>";
    return;
  }

  const data = await res.json();
  list.innerHTML = "";
  for (const item of data.items) {
    const li = document.createElement("li");
    li.textContent = `${item.quantity} ${item.unit} ${item.name}`;
    list.appendChild(li);
  }
}

document.getElementById("recipe-form").addEventListener("submit", createRecipe);
document.getElementById("load-plan").addEventListener("click", loadPlan);
document.getElementById("refresh-shopping-list").addEventListener("click", loadShoppingList);

loadRecipes();
loadPlan();
