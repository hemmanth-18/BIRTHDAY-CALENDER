document.querySelector("input[type=file]").addEventListener("change", function(){
    document.querySelector(".upload-box span").innerText = this.files[0].name;
});
