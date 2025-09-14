// Пример данных о членах династий 20.8
const dynastyData = {
    komissar_dynasty: [
    // левые
        { top: 13.4, left: 9.1, id: 2, baseRadius: 30 },
        { top: 37.5, left: 9.5, id: 4, baseRadius: 30 },
    // справа
        { top: 13.2, left: 90.1, id: 3, baseRadius: 30 },
    // по центру
        { top: 16, left: 50, id: 1, baseRadius: 50 },

    // снизу
        { top: 63, left: 23.8, id: 6, baseRadius: 30 },
        { top: 84.5, left: 13.5, id: 9, baseRadius: 30 },

        { top: 63, left: 44.6, id: 7, baseRadius: 30 },
        { top: 84.3, left: 34.4, id: 10, baseRadius: 30 },

        { top: 63, left: 65.4, id: 8, baseRadius: 30 },
        { top: 84.3, left: 55.2, id: 11, baseRadius: 30 },

        { top: 63, left: 86.2, id: 5, baseRadius: 30 },
        { top: 84.3, left: 76, id: 13, baseRadius: 30 },

        { top: 84.3, left: 92.8, id: 12, baseRadius: 30 }
    ],
    agarkov_dynasty: [
    // левые
        { top: 13.4, left: 9.1, id: 15, baseRadius: 30 },
        { top: 37.5, left: 9.5, id: 17, baseRadius: 30 },
    // справа
        { top: 13.2, left: 90.1, id: 16, baseRadius: 30 },
    // по центру
        { top: 16, left: 50, id: 14, baseRadius: 50 },

    // снизу
        { top: 63, left: 23.8, id: 18, baseRadius: 30 },
        { top: 84.5, left: 13.5, id: 22, baseRadius: 30 },

        { top: 63, left: 44.6, id: 19, baseRadius: 30 },
        { top: 84.3, left: 34.4, id: 23, baseRadius: 30 },

        { top: 63, left: 65.4, id: 20, baseRadius: 30 },
        { top: 84.3, left: 55.2, id: 24, baseRadius: 30 },

        { top: 63, left: 86.2, id: 21, baseRadius: 30 },
        { top: 84.3, left: 76, id: 25, baseRadius: 30 },
    ]
};

function createCircles() {
    const photoWrappers = document.querySelectorAll('.dynasty-photo-wrapper');

    photoWrappers.forEach(wrapper => {
        const image = wrapper.querySelector('.dynasty-photo');
        const dynastyKey = image.dataset.dynasty;

        if (!dynastyData[dynastyKey]) return;

        const members = dynastyData[dynastyKey];
        const imageWidth = image.offsetWidth;
        const imageHeight = image.offsetHeight;

        // Очищаем предыдущие круги
        wrapper.querySelectorAll('.dynasty-link').forEach(circle => circle.remove());

        members.forEach(member => {
            const circle = document.createElement('a');
            circle.classList.add('dynasty-link');
            circle.href = `/dynasti_man/${member.id}`;
            circle.style.position = 'absolute';
            circle.style.borderRadius = '50%';
            circle.style.transition = 'transform 0.3s, box-shadow 0.3s';
            circle.style.border = 'none'; //2px solid rgba(255, 255, 255, 0.6)
            circle.style.backgroundColor = 'transparent'; //rgba(0, 0, 0, 0.3)
            circle.style.cursor = 'pointer';

            // Вычисляем текущий радиус на основе базового радиуса и масштаба изображения
            const scale = imageWidth / 1000; // Предполагаем, что изначальная ширина изображения = 1000px
            const currentRadius = member.baseRadius * scale;

            // Позиционируем круг
            circle.style.top = `${(member.top / 100) * imageHeight}px`;
            circle.style.left = `${(member.left / 100) * imageWidth}px`;
            circle.style.width = `${currentRadius * 2}px`;
            circle.style.height = `${currentRadius * 2}px`;
            circle.style.transform = `translate(-50%, -50%)`;

            wrapper.appendChild(circle);
        });
    });
}

// Обновляем круги при загрузке страницы и при изменении размера окна
window.addEventListener('load', () => {
    const images = document.querySelectorAll('.dynasty-photo');
    let loadedImages = 0;

    images.forEach(image => {
        if (image.complete) {
            loadedImages++;
        } else {
            image.onload = () => {
                loadedImages++;
                if (loadedImages === images.length) {
                    createCircles();
                }
            };
        }
    });

    if (loadedImages === images.length) {
        createCircles();
    }
});

window.addEventListener('resize', createCircles);