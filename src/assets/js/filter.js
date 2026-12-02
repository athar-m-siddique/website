document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll(".filter");
  const cards = document.querySelectorAll(".project-card");
  const filters = { category: "all", domain: "all" };

  const updateCards = () => {
    cards.forEach((card) => {
      const matchesCategory =
        filters.category === "all" || card.dataset.category === filters.category;
      const matchesDomain =
        filters.domain === "all" || card.dataset.domains.split(",").includes(filters.domain);
      card.hidden = !matchesCategory || !matchesDomain;
    });
  };

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      const group = button.dataset.filterGroup;
      buttons.forEach((item) => {
        if (item.dataset.filterGroup === group) item.classList.remove("active");
      });
      button.classList.add("active");
      filters[group] = button.dataset.filter;
      updateCards();
    });
  });
});
