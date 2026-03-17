"""
Kafka Producer/Consumer for Sentinel AI
Message queue integration for async processing
"""

import json
import logging
from typing import Dict, Optional, Callable, Any
from datetime import datetime
import asyncio

logger = logging.getLogger(__name__)

# Try to import aiokafka, fallback to mock if not available
try:
    from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    logger.warning("aiokafka not installed, using mock Kafka")

from app.config import settings


class MockKafkaProducer:
    """Mock Kafka producer for development"""
    
    def __init__(self):
        self.messages = []
        self._started = False
    
    async def start(self):
        self._started = True
        logger.info("Mock Kafka producer started")
    
    async def stop(self):
        self._started = False
        logger.info("Mock Kafka producer stopped")
    
    async def send_and_wait(self, topic: str, value: bytes, key: bytes = None):
        message = {
            "topic": topic,
            "key": key.decode() if key else None,
            "value": json.loads(value.decode()),
            "timestamp": datetime.utcnow().isoformat()
        }
        self.messages.append(message)
        logger.debug(f"Mock Kafka: Published to {topic}")
        return True


class MockKafkaConsumer:
    """Mock Kafka consumer for development"""
    
    def __init__(self, *topics, **kwargs):
        self.topics = topics
        self._running = False
        self._callback = None
    
    async def start(self):
        self._running = True
        logger.info(f"Mock Kafka consumer started for topics: {self.topics}")
    
    async def stop(self):
        self._running = False
        logger.info("Mock Kafka consumer stopped")
    
    def __aiter__(self):
        return self
    
    async def __anext__(self):
        # In mock mode, we don't receive any messages
        await asyncio.sleep(10)  # Sleep to prevent busy loop
        raise StopAsyncIteration


class KafkaService:
    """
    Kafka service for Sentinel AI message queue operations.
    Handles publishing and consuming messages.
    """
    
    def __init__(self):
        self.producer: Optional[Any] = None
        self.consumers: Dict[str, Any] = {}
        self._is_mock = not KAFKA_AVAILABLE
    
    async def start_producer(self):
        """Initialize Kafka producer"""
        if self._is_mock:
            self.producer = MockKafkaProducer()
        else:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None
            )
        
        await self.producer.start()
        logger.info("Kafka producer started")
    
    async def stop_producer(self):
        """Stop Kafka producer"""
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")
    
    async def publish(self, topic: str, message: Dict, key: str = None):
        """
        Publish message to Kafka topic.
        
        Args:
            topic: Kafka topic name
            message: Message dictionary
            key: Optional partition key
        """
        if not self.producer:
            await self.start_producer()
        
        try:
            value = json.dumps(message).encode('utf-8')
            key_bytes = key.encode('utf-8') if key else None
            
            await self.producer.send_and_wait(topic, value=value, key=key_bytes)
            logger.debug(f"Published to {topic}: {message.get('message_id', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to publish to {topic}: {e}")
            raise
    
    async def publish_raw_message(self, message: Dict):
        """Publish raw message for processing"""
        await self.publish(settings.KAFKA_TOPIC_RAW, message, key=message.get('message_id'))
    
    async def publish_processed_message(self, message: Dict):
        """Publish processed message"""
        await self.publish(settings.KAFKA_TOPIC_PROCESSED, message, key=message.get('message_id'))
    
    async def publish_alert(self, alert: Dict):
        """Publish alert message"""
        await self.publish(settings.KAFKA_TOPIC_ALERTS, alert, key=alert.get('message_id'))
    
    async def publish_to_label_queue(self, item: Dict):
        """Publish item to labeling queue"""
        await self.publish(settings.KAFKA_TOPIC_LABELS, item, key=item.get('message_id'))
    
    async def start_consumer(
        self,
        topic: str,
        callback: Callable[[Dict], Any],
        group_id: str = None
    ):
        """
        Start a Kafka consumer for a topic.
        
        Args:
            topic: Topic to consume from
            callback: Async function to call for each message
            group_id: Consumer group ID
        """
        group_id = group_id or settings.KAFKA_CONSUMER_GROUP
        
        if self._is_mock:
            consumer = MockKafkaConsumer(topic, group_id=group_id)
        else:
            consumer = AIOKafkaConsumer(
                topic,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                group_id=group_id,
                value_deserializer=lambda v: json.loads(v.decode('utf-8'))
            )
        
        self.consumers[topic] = consumer
        await consumer.start()
        
        logger.info(f"Started consumer for topic: {topic}")
        
        # Start consuming in background
        asyncio.create_task(self._consume_loop(topic, consumer, callback))
    
    async def _consume_loop(self, topic: str, consumer: Any, callback: Callable):
        """Background loop to consume messages"""
        try:
            async for message in consumer:
                try:
                    await callback(message.value if hasattr(message, 'value') else message)
                except Exception as e:
                    logger.error(f"Error processing message from {topic}: {e}")
        except Exception as e:
            logger.error(f"Consumer loop error for {topic}: {e}")
        finally:
            await consumer.stop()
    
    async def stop_all_consumers(self):
        """Stop all consumers"""
        for topic, consumer in self.consumers.items():
            try:
                await consumer.stop()
                logger.info(f"Stopped consumer for {topic}")
            except Exception as e:
                logger.error(f"Error stopping consumer for {topic}: {e}")
        self.consumers.clear()


# Singleton instance
kafka_service = KafkaService()


# Processing worker function
async def process_raw_messages(message: Dict):
    """
    Worker function to process raw messages from Kafka.
    Runs inference and publishes results.
    """
    from app.services.inference import inference_service
    
    try:
        message_id = message.get('message_id')
        text = message.get('text', '')
        
        if not text:
            logger.warning(f"Empty text for message {message_id}")
            return
        
        # Run inference
        result = inference_service.process_message(
            message_id=message_id,
            text=text,
            source=message.get('source', 'kafka'),
            vehicle_id=message.get('vehicle_id'),
            route_id=message.get('route_id'),
            lat=message.get('lat'),
            lng=message.get('lng'),
            timestamp=message.get('timestamp'),
            language_hint=message.get('language_hint')
        )
        
        # Publish processed result
        await kafka_service.publish_processed_message(result)
        
        # Check if should alert
        if inference_service.should_auto_alert(result):
            alert = {
                "alert_id": str(uuid.uuid4()),
                "message_id": message_id,
                "text": text[:200],
                "severity": result['severity']['level'],
                "confidence": result['confidence'],
                "lat": result.get('lat'),
                "lng": result.get('lng'),
                "route_id": result.get('route_id'),
                "aspects": [a['aspect_type'] for a in result['aspects']],
                "created_at": datetime.utcnow().isoformat()
            }
            await kafka_service.publish_alert(alert)
            logger.info(f"Auto-alert triggered for message {message_id}")
        
        # Check if should go to label queue
        elif inference_service.should_human_verify(result):
            label_item = {
                "message_id": message_id,
                "text": text,
                "predicted_aspects": result['aspects'],
                "predicted_severity": result['severity']['level'],
                "predicted_confidence": result['confidence'],
                "priority": 1 if result['severity']['level'] == 'high' else 0,
                "created_at": datetime.utcnow().isoformat()
            }
            await kafka_service.publish_to_label_queue(label_item)
            logger.info(f"Added to label queue: {message_id}")
        
    except Exception as e:
        logger.error(f"Error processing message: {e}")


import uuid  # Import at module level for the worker function
