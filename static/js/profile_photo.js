const photoInput =
            document.getElementById("profile_photo");

        const selectedPhoto =
            document.getElementById("selected-photo");


        if (photoInput && selectedPhoto) {

            photoInput.addEventListener(
                "change",
                function () {

                    if (this.files.length > 0) {

                        selectedPhoto.textContent =
                            this.files[0].name;

                    } else {

                        selectedPhoto.textContent =
                            "JPG, PNG or WEBP · Maximum 5 MB";

                    }

                }
            );

        }
