
import torch
import cv2
import numpy as np
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1
from scipy.spatial.distance import cosine
import pickle
from typing import List, Tuple, Optional, Dict
from django.conf import settings
from pathlib import Path


class FaceRecognitionService:
    """Service class for face detection and recognition operations"""
    
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize MTCNN for face detection
        self.mtcnn = MTCNN(
            image_size=160,
            margin=20,
            min_face_size=20,
            thresholds=[0.6, 0.7, 0.7],
            factor=0.709,
            post_process=True,
            device=self.device,
            keep_all=True
        )
        
        # Initialize FaceNet model for face recognition
        self.resnet = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)
        
        # Recognition threshold
        self.threshold = getattr(settings, 'FACE_RECOGNITION_THRESHOLD', 0.6)
        self.confidence_threshold = getattr(settings, 'FACE_CONFIDENCE_THRESHOLD', 0.7)
    
    
    def detect_face(self, image: np.ndarray) -> Tuple[bool, Optional[np.ndarray], Optional[List]]:
        """
        Detect faces in an image
        
        Args:
            image: Input image as numpy array (BGR format from OpenCV)
            
        Returns:
            Tuple of (success, face_image, boxes)
        """
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Detect faces
            boxes, probs = self.mtcnn.detect(pil_image)
            
            if boxes is None or len(boxes) == 0:
                return False, None, None
            
            # Get the face with highest probability
            best_idx = np.argmax(probs)
            box = boxes[best_idx]
            prob = probs[best_idx]
            
            if prob < 0.9:  # Low confidence detection
                return False, None, None
            
            # Extract face region
            x1, y1, x2, y2 = [int(b) for b in box]
            face = rgb_image[y1:y2, x1:x2]
            
            return True, face, boxes.tolist()
            
        except Exception as e:
            print(f"Error in face detection: {str(e)}")
            return False, None, None
    
    
    def extract_face_encoding(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract face encoding from image
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            128-dimensional face encoding or None
        """
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Get face tensor
            face_tensor = self.mtcnn(pil_image)
            
            if face_tensor is None:
                return None
            
            # Handle multiple faces - take the first one
            if len(face_tensor.shape) == 4:
                face_tensor = face_tensor[0]
            
            # Get embedding
            with torch.no_grad():
                face_tensor = face_tensor.unsqueeze(0).to(self.device)
                embedding = self.resnet(face_tensor).cpu().numpy().flatten()
            
            return embedding
            
        except Exception as e:
            print(f"Error extracting face encoding: {str(e)}")
            return None
    
    
    def extract_encoding_from_file(self, image_path: str) -> Optional[np.ndarray]:
        """
        Extract face encoding from image file
        
        Args:
            image_path: Path to image file
            
        Returns:
            128-dimensional face encoding or None
        """
        try:
            image = cv2.imread(image_path)
            if image is None:
                return None
            
            return self.extract_face_encoding(image)
            
        except Exception as e:
            print(f"Error reading image file: {str(e)}")
            return None
    
    
    def compare_faces(self, encoding1: np.ndarray, encoding2: np.ndarray) -> Tuple[bool, float]:
        """
        Compare two face encodings
        
        Args:
            encoding1: First face encoding
            encoding2: Second face encoding
            
        Returns:
            Tuple of (is_match, similarity_score)
        """
        try:
            # Calculate cosine similarity
            similarity = 1 - cosine(encoding1, encoding2)
            
            # Check if faces match based on threshold
            is_match = similarity > self.threshold
            
            return is_match, similarity
            
        except Exception as e:
            print(f"Error comparing faces: {str(e)}")
            return False, 0.0
    
    
    def recognize_face(self, image: np.ndarray, known_encodings: Dict[str, List[np.ndarray]]) -> Tuple[Optional[str], float, List]:
        """
        Recognize face in image against known encodings
        
        Args:
            image: Input image as numpy array
            known_encodings: Dictionary mapping employee_ids to list of face encodings
            
        Returns:
            Tuple of (employee_id, confidence, all_boxes)
        """
        try:
            # Detect faces in image
            success, face_img, boxes = self.detect_face(image)
            
            if not success:
                return None, 0.0, []
            
            # Extract encoding from detected face
            encoding = self.extract_face_encoding(image)
            
            if encoding is None:
                return None, 0.0, boxes if boxes else []
            
            # Compare with known encodings
            best_match = None
            best_similarity = 0.0
            
            for employee_id, encodings_list in known_encodings.items():
                for known_encoding in encodings_list:
                    is_match, similarity = self.compare_faces(encoding, known_encoding)
                    
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_match = employee_id
            
            # Check if best match meets confidence threshold
            if best_similarity < self.confidence_threshold:
                return None, best_similarity, boxes if boxes else []
            
            return best_match, best_similarity, boxes if boxes else []
            
        except Exception as e:
            print(f"Error in face recognition: {str(e)}")
            return None, 0.0, []
    
    
    def recognize_multiple_faces(self, image: np.ndarray, known_encodings: Dict[str, List[np.ndarray]]) -> List[Dict]:
        """
        Recognize multiple faces in image
        
        Args:
            image: Input image as numpy array
            known_encodings: Dictionary mapping employee_ids to list of face encodings
            
        Returns:
            List of dictionaries containing recognition results
        """
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Detect all faces
            boxes, probs = self.mtcnn.detect(pil_image)
            
            if boxes is None or len(boxes) == 0:
                return []
            
            results = []
            
            # Process each detected face
            for idx, (box, prob) in enumerate(zip(boxes, probs)):
                if prob < 0.9:
                    continue
                
                # Extract face region
                x1, y1, x2, y2 = [int(b) for b in box]
                face_region = image[y1:y2, x1:x2]
                
                # Extract encoding
                encoding = self.extract_face_encoding(face_region)
                
                if encoding is None:
                    continue
                
                # Find best match
                best_match = None
                best_similarity = 0.0
                
                for employee_id, encodings_list in known_encodings.items():
                    for known_encoding in encodings_list:
                        is_match, similarity = self.compare_faces(encoding, known_encoding)
                        
                        if similarity > best_similarity:
                            best_similarity = similarity
                            best_match = employee_id
                
                # Add to results if confidence met
                if best_similarity >= self.confidence_threshold:
                    results.append({
                        'employee_id': best_match,
                        'confidence': best_similarity,
                        'box': box.tolist(),
                        'probability': float(prob)
                    })
            
            return results
            
        except Exception as e:
            print(f"Error in multiple face recognition: {str(e)}")
            return []
    
    
    def validate_face_quality(self, image: np.ndarray) -> Tuple[bool, str]:
        """
        Validate if face image quality is acceptable
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Tuple of (is_valid, message)
        """
        try:
            # Check image size
            if image.shape[0] < 100 or image.shape[1] < 100:
                return False, "Image too small"
            
            # Detect face
            success, face_img, boxes = self.detect_face(image)
            
            if not success:
                return False, "No face detected"
            
            # Check face size
            if boxes is not None and len(boxes) > 0:
                box = boxes[0]
                face_width = box[2] - box[0]
                face_height = box[3] - box[1]
                
                if face_width < 80 or face_height < 80:
                    return False, "Face too small in image"
            
            # Check brightness
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            
            if brightness < 50:
                return False, "Image too dark"
            elif brightness > 200:
                return False, "Image too bright"
            
            # Check blur
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            if laplacian_var < 100:
                return False, "Image too blurry"
            
            return True, "Face quality acceptable"
            
        except Exception as e:
            return False, f"Error validating face quality: {str(e)}"
    
    
    def serialize_encoding(self, encoding: np.ndarray) -> bytes:
        """Serialize face encoding to bytes for database storage"""
        return pickle.dumps(encoding)
    
    
    def deserialize_encoding(self, encoding_bytes: bytes) -> np.ndarray:
        """Deserialize face encoding from bytes"""
        return pickle.loads(encoding_bytes)
    
    
    def draw_face_boxes(self, image: np.ndarray, boxes: List, labels: List[str] = None, confidences: List[float] = None) -> np.ndarray:
        """
        Draw bounding boxes and labels on image
        
        Args:
            image: Input image
            boxes: List of bounding boxes
            labels: Optional list of labels
            confidences: Optional list of confidence scores
            
        Returns:
            Image with drawn boxes
        """
        output = image.copy()
        
        for idx, box in enumerate(boxes):
            x1, y1, x2, y2 = [int(b) for b in box]
            
            # Draw rectangle
            cv2.rectangle(output, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Add label if provided
            if labels and idx < len(labels):
                label = labels[idx]
                if confidences and idx < len(confidences):
                    label = f"{label} ({confidences[idx]:.2f})"
                
                # Draw label background
                (text_width, text_height), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(output, (x1, y1 - text_height - 10), (x1 + text_width, y1), (0, 255, 0), -1)
                
                # Draw label text
                cv2.putText(output, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        return output


# Singleton instance
_face_recognition_service = None

def get_face_recognition_service() -> FaceRecognitionService:
    """Get or create singleton face recognition service instance"""
    global _face_recognition_service
    if _face_recognition_service is None:
        _face_recognition_service = FaceRecognitionService()
    return _face_recognition_service