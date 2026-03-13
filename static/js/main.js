document.addEventListener("DOMContentLoaded", () => {
  const fileInput = document.getElementById("image-input");
  const fileLabelText = document.getElementById("file-label-text");
  const form = document.getElementById("upload-form");
  const spinner = document.getElementById("upload-spinner");

  if (fileInput && fileLabelText) {
    fileInput.addEventListener("change", () => {
      if (fileInput.files && fileInput.files.length > 0) {
        const file = fileInput.files[0];
        fileLabelText.textContent = file.name;
      } else {
        fileLabelText.textContent = "Choose an image";
      }
    });
  }

  if (form && spinner) {
    form.addEventListener("submit", () => {
      spinner.classList.remove("hidden");
    });
  }
});

