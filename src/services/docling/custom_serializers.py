from typing import Any
from typing_extensions import override

from docling_core.types.doc.document import (
    DoclingDocument,
    PictureItem,
    PictureDescriptionData,
    PictureClassificationData,
    PictureMoleculeData,
)
from docling_core.transforms.serializer.base import BaseDocSerializer, SerializationResult
from docling_core.transforms.serializer.common import create_ser_result
from docling_core.transforms.serializer.markdown import (
    MarkdownPictureSerializer,
    MarkdownTableSerializer,
)
from docling_core.transforms.chunker.hierarchical_chunker import (
    ChunkingDocSerializer,
    ChunkingSerializerProvider,
)
from src.utils.enums import PictureAnnotationLabel


# Format strings for picture annotation serialization
PICTURE_DESCRIPTION_FORMAT = "{label}: {text}"
PICTURE_TYPE_FORMAT = "{label}: {class_name}"
SMILES_FORMAT = "{label}: {smi}"
ANNOTATION_JSON_FORMAT = "{label}: {json}"
ANNOTATION_REPR_FORMAT = "{label}: {repr}"


class AnyAnnotationPictureSerializer(MarkdownPictureSerializer):
    """
    Custom picture serializer that handles all annotation types including
    PictureDescriptionData, PictureClassificationData, PictureMoleculeData,
    and any other annotation types with a generic fallback.
    """
    
    @override
    def serialize(
        self,
        *,
        item: PictureItem,
        doc_serializer: BaseDocSerializer,
        doc: DoclingDocument,
        **kwargs: Any,
    ) -> SerializationResult:
        """
        Serialize picture item with all its annotations.
        
        Args:
            item: The picture item to serialize
            doc_serializer: The document serializer instance
            doc: The parent document
            **kwargs: Additional keyword arguments
            
        Returns:
            SerializationResult containing the serialized text and span source
        """
        parts: list[str] = []
        
        for ann in item.annotations:
            if isinstance(ann, PictureDescriptionData):
                parts.append(
                    PICTURE_DESCRIPTION_FORMAT.format(
                        label=PictureAnnotationLabel.PICTURE_DESCRIPTION.value,
                        text=ann.text
                    )
                )
            elif isinstance(ann, PictureClassificationData):
                if ann.predicted_classes:
                    class_name = ann.predicted_classes[0].class_name
                    parts.append(
                        PICTURE_TYPE_FORMAT.format(
                            label=PictureAnnotationLabel.PICTURE_TYPE.value,
                            class_name=class_name
                        )
                    )
            elif isinstance(ann, PictureMoleculeData):
                parts.append(
                    SMILES_FORMAT.format(
                        label=PictureAnnotationLabel.SMILES.value,
                        smi=ann.smi
                    )
                )
            else:
                # Generic fallback for any other annotation type
                parts.append(self._serialize_unknown_annotation(ann))
        
        text = doc_serializer.post_process(text="\n".join(parts))
        return create_ser_result(text=text, span_source=item)
    
    def _serialize_unknown_annotation(self, ann: Any) -> str:
        """
        Serialize an unknown annotation type with fallback strategies.
        
        Args:
            ann: The annotation object of unknown type
            
        Returns:
            Serialized string representation of the annotation
        """
        label = PictureAnnotationLabel.ANNOTATION.value
        try:
            json_str = ann.model_dump_json()
            return ANNOTATION_JSON_FORMAT.format(label=label, json=json_str)
        except Exception:
            repr_str = repr(ann)
            return ANNOTATION_REPR_FORMAT.format(label=label, repr=repr_str)


class MDTableSerializerProvider(ChunkingSerializerProvider):
    """
    Custom serializer provider that configures ChunkingDocSerializer with
    MarkdownTableSerializer for tables and AnyAnnotationPictureSerializer for pictures.
    """
    
    def __init__(
        self,
        table_serializer: MarkdownTableSerializer | None = None,
        picture_serializer: AnyAnnotationPictureSerializer | None = None,
    ):
        """
        Initialize the serializer provider with custom serializers.
        
        Args:
            table_serializer: Table serializer instance (defaults to MarkdownTableSerializer)
            picture_serializer: Picture serializer instance (defaults to AnyAnnotationPictureSerializer)
        """
        self._table_serializer = table_serializer
        self._picture_serializer = picture_serializer
    
    def get_serializer(self, doc: DoclingDocument) -> ChunkingDocSerializer:
        """
        Get a ChunkingDocSerializer configured with custom table and picture serializers.
        
        Args:
            doc: The document to serialize
            
        Returns:
            Configured ChunkingDocSerializer instance
        """
        return ChunkingDocSerializer(
            doc=doc,
            table_serializer=self._table_serializer,
            picture_serializer=self._picture_serializer,
        )

