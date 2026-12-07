let vehicleGrid;

function makeBlankRow() {
  return {
    owner: "",
    categ: "",
    identification_nr: "",
    zona: "",
    nr_aviz: "",
    data_inceput: "",
    data_sfarsit: "",
    descriere: ""
  };
}

document.addEventListener("DOMContentLoaded", function () {
  const container = document.getElementById("vehicleTable");
  const saveButton = document.getElementById("saveButton");
  const returnButton = document.getElementById("returnButton");

  if (returnButton) {
    returnButton.addEventListener("click", function () {
      const targetUrl = returnButton.dataset.url || returnButton.getAttribute("url");
      if (targetUrl) {
        window.location.href = targetUrl;
      }
    });
  }

  // Only run grid logic on pages that have both #vehicleTable and #saveButton
  if (!container || !saveButton) {
    return;
  }

  fetch(dropdownDataUrl)
    .then(res => {
      if (!res.ok) throw new Error("Failed to fetch dropdown data");
      return res.json();
    })
    .then(data => {
      if (vehicleGrid) {
        vehicleGrid.destroy();
      }

      const initialRows = Array.from({ length: 10 }, makeBlankRow);

      vehicleGrid = new Tabulator("#vehicleTable", {
        data: initialRows,
        height: "400px",
        layout: "fitColumns",
        clipboard: true,
        clipboardPasteAction: "insert",
        columns: [
          { title: "Proprietar", field: "owner", editor: "input" },
          {
            title: "Categorie",
            field: "categ",
            editor: "list",
            editorParams: { values: data.categories || [], autocomplete: true }
          },
          { title: "Numar vehicul", field: "identification_nr", editor: "input" },
          {
            title: "Zona",
            field: "zona",
            editor: "list",
            editorParams: { values: data.areas || [], autocomplete: true }
          },
          { title: "Aviz #", field: "nr_aviz", editor: "input" },
          {
            title: "Data start",
            field: "data_inceput",
            editor: "input",
            headerTooltip: "DD-MM-YYYY or YYYY-MM-DD"
          },
          {
            title: "Data sfarsit",
            field: "data_sfarsit",
            editor: "input",
            headerTooltip: "DD-MM-YYYY or YYYY-MM-DD"
          },
          { title: "Descriere", field: "descriere", editor: "input" }
        ]
      });

      // Attach cellEdited listener inside after vehicleGrid is created
      vehicleGrid.on("cellEdited", function (cell) {
        const rows = vehicleGrid.getRows();
        const lastRow = rows[rows.length - 1];
        if (lastRow && cell.getRow() === lastRow) {
          const val = String(cell.getValue() ?? "").trim();
          if (val !== "") {
            vehicleGrid.addRow(makeBlankRow(), false);
          }
        }
      });
    })
    .catch(err => {
      console.error("Dropdown data load failed:", err);
      alert("Could not load dropdown options.");
    });

  saveButton.addEventListener("click", function () {
    if (!vehicleGrid) return;

    const validData = vehicleGrid.getData()
      .map(row => [
        row.owner || "",
        row.categ || "",
        row.identification_nr || "",
        row.zona || "",
        row.nr_aviz || "",
        row.data_inceput || "",
        row.data_sfarsit || "",
        row.descriere || ""
      ])
      .filter(row => row.some(cell => String(cell).trim() !== ""));

    fetch(vehicleSaveUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken
      },
      body: JSON.stringify(validData)
    })
      .then(res => res.json().then(body => ({ ok: res.ok, body })))
      .then(({ ok, body }) => {
        alert(body.message || (ok ? "Saved successfully." : "Failed to save vehicle data."));
      })
      .catch(err => {
        console.error("Save failed:", err);
        alert("Failed to save vehicle data.");
      });
  });
});