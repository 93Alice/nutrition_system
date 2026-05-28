import logging
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.domain.interfaces.food_repository import IFoodRepository
from app.domain.entities.food import FoodEntity
from app.infrastructure.database.models import FoodORM, FoodNutrientORM
from app.infrastructure.mappers.food_acl_mapper import FoodAclMapper

logger = logging.getLogger(__name__)

_BATCH_SIZE = 200


class FoodRepository(IFoodRepository):

    def __init__(self, db_session: Session) -> None:
        self.db = db_session

    def get_by_code(self, code: str) -> Optional[FoodEntity]:
        orm = (
            self.db.query(FoodORM)
            .filter(FoodORM.integration_code == code)
            .first()
        )
        return FoodAclMapper.to_domain(orm) if orm else None

    def get_all(self) -> List[FoodEntity]:
        result: List[FoodEntity] = []

        try:
            query = (
                self.db.query(FoodORM)
                .options(selectinload(FoodORM.nutrients))
                .yield_per(_BATCH_SIZE)
            )
            for orm in query:
                try:
                    entity = FoodAclMapper.to_domain(orm)
                    result.append(entity)
                except Exception as exc:
                    logger.debug(
                        "[FoodRepository.get_all] 單筆轉換失敗 (%s): %s",
                        getattr(orm, "integration_code", "unknown"), exc,
                    )
        except Exception as exc:
            logger.error("[FoodRepository.get_all] 查詢失敗：%s", exc, exc_info=True)

        return result

    def search_by_keyword(
        self,
        keyword: str,
        limit: int = 10,
    ) -> List[FoodEntity]:
        q = self.db.query(FoodORM)

        if keyword:
            pattern = f"%{keyword}%"
            q = q.filter(
                or_(
                    FoodORM.sample_name_zh.ilike(pattern),
                    FoodORM.common_names.ilike(pattern),
                    FoodORM.integration_code.ilike(pattern),
                )
            )
        else:
            q = q.order_by(FoodORM.id.desc())

        orms = q.limit(limit).all()

        return [
            FoodEntity(
                integration_code=orm.integration_code,
                sample_name_zh=orm.sample_name_zh,
                sample_name_en=orm.sample_name_en,
                category_name=orm.category_name,
                nutrients=[],
            )
            for orm in orms
        ]

    def save(self, entity: FoodEntity) -> None:
        try:
            existing_orm = (
                self.db.query(FoodORM)
                .filter(FoodORM.integration_code == entity.integration_code)
                .first()
            )

            if existing_orm:
                self._update_orm_fields(existing_orm, entity)
                target_orm = existing_orm
                self.db.query(FoodNutrientORM).filter(
                    FoodNutrientORM.food_id == target_orm.id
                ).delete()
            else:
                target_orm = FoodORM(integration_code=entity.integration_code)
                self._update_orm_fields(target_orm, entity)
                self.db.add(target_orm)
                self.db.flush() 

            if entity.nutrients:
                new_nutrients = [
                    FoodNutrientORM(
                        food_id=target_orm.id,
                        nutrient_name=n.name,
                        value_per_100g=n.value,
                        numeric_value=n.numeric_amount,
                        unit=n.unit,
                        analysis_category=n.analysis_category,
                    )
                    for n in entity.nutrients
                ]
                self.db.bulk_save_objects(new_nutrients)

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

    @staticmethod
    def _update_orm_fields(orm: FoodORM, entity: FoodEntity) -> None:
        orm.sample_name_zh      = entity.sample_name_zh
        orm.sample_name_en      = entity.sample_name_en
        orm.category_name       = entity.category_name
        orm.content_description = entity.content_description
        orm.common_names        = entity.common_names
        orm.waste_rate          = entity.waste_rate