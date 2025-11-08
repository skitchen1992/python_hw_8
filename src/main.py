import json
import re
from datetime import date
from pathlib import Path
from typing import Annotated, Union
from uuid import uuid4
import phonenumbers
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class Order(BaseModel):
    last_name: Annotated[
        str,
        Field(description="Фамилия с заглавной буквы, содержит только кириллицу"),
    ]
    first_name: Annotated[
        str,
        Field(description="Имя с заглавной буквы, содержит только кириллицу"),
    ]
    birth_date: date = Field(description="Дата рождения")
    phone_number: Union[int, str] = Field(description="Номер телефона")
    email: EmailStr = Field(description="E-mail адрес")

    @field_validator("phone_number", mode="before")
    @classmethod
    def convert_phone_to_str(cls, v: Union[int, str]) -> str:
        """Преобразование номера телефона в строку"""
        if isinstance(v, int):
            return str(v)
        return v

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_cyrillic_name(cls, v: str) -> str:
        """Валидация фамилии и имени: только кириллица, с заглавной буквы"""
        if not v:
            raise ValueError("Поле не может быть пустым")

        # Проверка на кириллицу
        cyrillic_pattern = re.compile(r"^[А-ЯЁа-яё]+$")
        if not cyrillic_pattern.match(v):
            raise ValueError("Поле должно содержать только кириллические символы")

        # Проверка на заглавную букву
        if not v[0].isupper():
            raise ValueError("Поле должно начинаться с заглавной буквы")

        return v

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, v: str) -> str:
        """Валидация номера телефона"""
        if not v:
            raise ValueError("Номер телефона не может быть пустым")

        # Преобразуем в строку, если это еще не строка
        phone_str = str(v).strip()

        # Если номер начинается с 7 или 8 (российский формат), добавляем +
        if phone_str.startswith("7") and len(phone_str) == 11:
            phone_str = "+" + phone_str
        elif phone_str.startswith("8") and len(phone_str) == 11:
            phone_str = "+7" + phone_str[1:]
        elif not phone_str.startswith("+"):
            # Если номер не начинается с +, пробуем определить регион
            phone_str = "+" + phone_str

        try:
            # Пробуем распарсить номер телефона с регионом RU по умолчанию
            parsed_number = phonenumbers.parse(phone_str, "RU")
            if not phonenumbers.is_valid_number(parsed_number):
                raise ValueError("Номер телефона недействителен")
            # Возвращаем номер в международном формате
            return phonenumbers.format_number(
                parsed_number, phonenumbers.PhoneNumberFormat.E164
            )
        except phonenumbers.NumberParseException:
            raise ValueError("Неверный формат номера телефона")

    @model_validator(mode="after")
    def validate_model(self):
        """Дополнительная валидация модели"""
        return self


app = FastAPI(title="Сервис сбора обращений абонентов")


@app.post("/order")
def create_order(order: Order):
    """Создание обращения абонента"""
    # Создаем директорию для хранения обращений, если её нет
    orders_dir = Path("orders")
    orders_dir.mkdir(exist_ok=True)

    # Генерируем уникальное имя файла
    file_name = f"order_{uuid4().hex}.json"
    file_path = orders_dir / file_name

    # Сохраняем данные в JSON файл
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(
                order.model_dump(mode="json"),
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Ошибка при сохранении файла: {str(e)}"
        )

    return {
        "message": "Обращение успешно создано",
        "order": order.model_dump(mode="json"),
        "file_path": str(file_path),
    }
