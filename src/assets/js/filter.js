document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll(".filter");
  const cards = document.querySelectorAll(".project-card");

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      buttons.forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      const filter = button.dataset.filter;
      cards.forEach((card) => {
        card.hidden = filter !== "all" && !card.dataset.domains.split(",").includes(filter);
      });
    });
  });
});
