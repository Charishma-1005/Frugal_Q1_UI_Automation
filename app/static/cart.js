const cart = document.querySelector("#cart");
function emit(kind, data) {
  window.dispatchEvent(new CustomEvent("shop", {detail:{kind, data}}));
}
function render() {
  cart.hidden = location.hash !== "#cart";
  document.querySelector("#listing").hidden = !cart.hidden;
  const line = JSON.parse(sessionStorage.getItem("line"));
  if (cart.hidden || !line) return;
  cart.innerHTML = `<h1>Your cart</h1><h2></h2>
    <label>Quantity <input type=number min=1 max=99 required></label>
    <button>Update</button><p id=total></p><p role=status></p><p role=alert></p>`;
  cart.querySelector("h2").textContent = line.name + " / " + line.size;
  const input = cart.querySelector("input");
  const button = cart.querySelector("button");
  const status = cart.querySelector("[role=status]");
  const alert = cart.querySelector("[role=alert]");
  function refresh() {
    input.value = line.quantity;
    cart.querySelector("#total").textContent = "Total $" + (line.price * line.quantity).toFixed(2);
  }
  refresh();
  button.onclick = async () => {
    if (!input.reportValidity()) return;
    const quantity = input.valueAsNumber;
    button.disabled = true;
    status.textContent = "Updating";
    alert.textContent = "";
    try {
      const response = await fetch("/api/cart/" + line.id, {
        method:"PUT", headers:{"Content-Type":"application/json"}, body:JSON.stringify({quantity})
      });
      const data = await response.json();
      emit("received", data);
      if (!response.ok || data.id !== line.id || data.price !== line.price ||
          !Number.isInteger(data.quantity) || data.quantity !== quantity) {
        throw Error("Invalid cart response");
      }
      line.quantity = quantity;
      sessionStorage.setItem("line", JSON.stringify(line));
      status.textContent = "Updated";
      emit("accepted", line);
    } catch (error) {
      status.textContent = "";
      alert.textContent = "Update rejected. Previous quantity retained.";
      console.error(error.message);
      emit("rejected", error.message);
    } finally {
      refresh();
      button.disabled = false;
      emit("settled", line);
    }
  };
}
window.addEventListener("hashchange", render);
render();
