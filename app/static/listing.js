const host = document.querySelector("#listing");
host.setAttribute("aria-busy", "true");
host.innerHTML = "<h1>Essentials</h1><div class=skeleton></div><div class=skeleton></div>";
const products = await (await fetch("/api/products")).json();
const cards = products.map(product => {
  const card = document.createElement("article");
  card.innerHTML = `<h2>${product.name} · $${product.price}</h2>
    <button class="size" aria-expanded="false">Choose size</button>
    <span hidden><button>S</button> <button>M</button></span>
    <button disabled>Add to cart</button>`;
  const selector = card.querySelector(".size");
  const options = card.querySelector("span");
  const add = card.querySelector(":disabled");
  selector.onclick = () => {
    options.hidden = false;
    selector.setAttribute("aria-expanded", "true");
  };
  options.onclick = event => {
    if (!event.target.matches("button")) return;
    const size = event.target.textContent;
    selector.textContent = "Size " + size;
    selector.setAttribute("aria-expanded", "false");
    options.hidden = true;
    add.disabled = false;
    add.onclick = () => {
      sessionStorage.setItem("line", JSON.stringify({...product, size, quantity:1}));
      add.textContent = "Added";
    };
  };
  return card;
});
host.replaceChildren(host.firstElementChild, ...cards);
host.setAttribute("aria-busy", "false");
