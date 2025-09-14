let currentStartId = 0;
let currentLimitId = 15;
let currentFamilia = "";
let currentIma = "";
let currentOtchestvo = "";
let currentOrderKategory = "id";

function searchParticipants(DopolnitelnResults = false) {
    console.log(document.getElementById('order_kategory').value, currentOrderKategory);
    let familia = "";
    let ima = "";
    let otchestvo = "";
    let orderKategory = "id";

    if (DopolnitelnResults === false) {
        currentStartId = 0
        familia = document.getElementById('familia').value;
        ima = document.getElementById('ima').value;
        otchestvo = document.getElementById('otchestvo').value;
        orderKategory = document.getElementById('order_kategory').value;
    } else {
        familia = currentFamilia;
        ima = currentIma;
        otchestvo = currentOtchestvo;
        orderKategory = currentOrderKategory;

    };
    console.log(orderKategory);
    const startId =  currentStartId;
    const limitId =  currentLimitId;
    currentFamilia = familia;
    currentIma = ima;
    currentOtchestvo = otchestvo;
    currentOrderKategory = orderKategory;


    // Создаем объект для категории поиска
    const kategory = {"is_graduate": 1};
    if (familia) kategory.familia = familia;
    if (ima) kategory.ima = ima;
    if (otchestvo) kategory.otchestvo = otchestvo;

    const requestData = {
        start_id: parseInt(startId),
        limit_id: parseInt(limitId),
        kategory: kategory,
        order_kategory: orderKategory || "id", // по умолчанию сортировка по id
        is_graduate: 1 // добавляем фильтр для выпускников
    };

    fetch('/poisk/participant', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken // Передача CSRF-токена в заголовке
        },
        body: JSON.stringify(requestData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            if (DopolnitelnResults === false) {
                displayResults(data.message, true);
            } else {
                displayResults(data.message, false);
            };
            const lastId = data.message.length > 0 ? data.message[data.message.length - 1].id : 0;
            currentStartId = lastId;
            console.log("Максимальный id: ", lastId);

            console.log(limitId,  startId, data.message.length, lastId);
            if (data.message.length === limitId) {
                document.getElementById('load-more').style.display = 'block';
            } else {
                document.getElementById('load-more').style.display = 'none';
            }
        } else {
            alert(data.message);
        }
    })
    .catch(error => {
        alert('Ошибка при выполнении запроса: ' + error.message);
    });
}

function displayResults(participants, clearResults = false) {
    const resultsContainer = document.getElementById('results');

    if (clearResults === true) {
        resultsContainer.innerHTML = ''; // Очищаем контейнер перед добавлением новых
    }

    participants.forEach(participant => {
        const participantDiv = document.createElement('div');
        participantDiv.classList.add('participant');

        const participantImageUrl = participant.main_image_url ? `static/${participant.main_image_url}` : 'static/images/example_profile.jpg';

        participantDiv.innerHTML = `
            <a href="/hero/${ participant.id }">
                ${ participant.familia } ${ participant.ima } ${ participant.otchestvo }
            </a>
            <p>
                <img src="${participantImageUrl}" alt="${participant.familia}" width="100">
            </p>
        `;


        resultsContainer.appendChild(participantDiv);
    });
}

document.addEventListener('DOMContentLoaded', () => {
    const contactBtn = document.querySelector('.contact-buttons .button');
    const contactModal = document.getElementById('contact-modal');

    if (contactBtn && contactModal) {
        contactBtn.addEventListener('click', () => {
            contactModal.style.display = 'flex';
        });

        window.addEventListener('click', (event) => {
            if (event.target === contactModal) {
                contactModal.style.display = 'none';
            }
        });
    } else {
        console.error('Не все элементы найдены: contactBtn или contactModal');
    }
});


