export function showView(viewId) {

  document
    .querySelectorAll(".view")
    .forEach(view => {
      view.classList.remove("active");
    });

  document
    .getElementById(viewId)
    .classList.add("active");

  document
    .querySelectorAll(".nav-link")
    .forEach(link => {

      if (link.dataset.view === viewId) {
        link.classList.add("active");
      } else {
        link.classList.remove("active");
      }

    });

}