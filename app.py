from flask import Flask, request, jsonify, render_template, send_from_directory
import os
import numpy as np
from PIL import Image
import io
import base64
import matplotlib
matplotlib.use('Agg')  # Non-GUI backend to avoid tkinter threading issues
import matplotlib.pyplot as plt
from transformers import pipeline, AutoModelForImageClassification, AutoImageProcessor
import torch
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Define paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')

# All disorders
DISORDERS = [
    'Depression', 'Anxiety', 'Bipolar Disorder', 'PTSD', 'OCD', 
    'ADHD', 'Schizophrenia', 'Eating Disorder', 'Personality Disorder', 'Healthy Mood'
]

# Expanded and balanced condition mappings
CONDITION_MAPPINGS = {
    'sadness': {'Depression': 0.7, 'Bipolar Disorder': 0.2, 'Eating Disorder': 0.1},
    'grief': {'Depression': 0.8, 'PTSD': 0.2},
    'disappointment': {'Depression': 0.6, 'Anxiety': 0.3, 'Personality Disorder': 0.1},
    'anger': {'Anxiety': 0.5, 'Personality Disorder': 0.3, 'Bipolar Disorder': 0.2},
    'fear': {'Anxiety': 0.6, 'PTSD': 0.3, 'OCD': 0.1},
    'nervousness': {'Anxiety': 0.7, 'ADHD': 0.2, 'OCD': 0.1},
    'disgust': {'PTSD': 0.5, 'OCD': 0.3, 'Eating Disorder': 0.2},
    'fearful': {'PTSD': 0.6, 'Anxiety': 0.3, 'Schizophrenia': 0.1},
    'surprise': {'Bipolar Disorder': 0.5, 'ADHD': 0.3, 'Healthy Mood': 0.2},
    'excitement': {'Bipolar Disorder': 0.6, 'Healthy Mood': 0.3, 'ADHD': 0.1},
    'obsession': {'OCD': 0.8, 'Anxiety': 0.2},
    'confusion': {'ADHD': 0.6, 'Schizophrenia': 0.3, 'Personality Disorder': 0.1},
    'disapproval': {'Schizophrenia': 0.5, 'Personality Disorder': 0.3, 'Anxiety': 0.2},
    'annoyance': {'Personality Disorder': 0.6, 'Anxiety': 0.3, 'Bipolar Disorder': 0.1},
    'guilt': {'Eating Disorder': 0.6, 'Depression': 0.3, 'PTSD': 0.1},
    'shame': {'Eating Disorder': 0.7, 'Depression': 0.2, 'Personality Disorder': 0.1},
    'joy': {'Healthy Mood': 0.8, 'Bipolar Disorder': 0.2},
    'neutral': {'Healthy Mood': 0.7, 'Depression': 0.2, 'Anxiety': 0.1},
    'admiration': {'Healthy Mood': 0.7, 'Bipolar Disorder': 0.3},
    'amusement': {'Healthy Mood': 0.6, 'ADHD': 0.3, 'Bipolar Disorder': 0.1},
    'happy': {'Healthy Mood': 0.8, 'Bipolar Disorder': 0.2},
    'calm': {'Healthy Mood': 0.7, 'Anxiety': 0.2, 'Depression': 0.1},
    'curiosity': {'ADHD': 0.6, 'Healthy Mood': 0.3, 'Bipolar Disorder': 0.1},
    'realization': {'Schizophrenia': 0.5, 'ADHD': 0.3, 'OCD': 0.2},
    'embarrassment': {'Personality Disorder': 0.6, 'Anxiety': 0.3, 'Eating Disorder': 0.1},
    'desire': {'Bipolar Disorder': 0.5, 'Personality Disorder': 0.3, 'Healthy Mood': 0.2},
    'pride': {'Healthy Mood': 0.6, 'Bipolar Disorder': 0.3, 'Personality Disorder': 0.1},
    'relief': {'Healthy Mood': 0.7, 'Anxiety': 0.2, 'PTSD': 0.1}
}

REMEDIES = {
    'Depression': [
        {'text': 'National Suicide Prevention Lifeline', 'link': 'https://988lifeline.org/', 'phone': '1-800-273-8255'},
        {'text': 'Practice daily mindfulness meditation', 'link': 'https://www.headspace.com/'},
        {'text': 'Cognitive Behavioral Therapy resources', 'link': 'https://www.apa.org/ptsd-guideline/patients-and-families/cognitive-behavioral'}
    ],
    'Anxiety': [
        {'text': 'Anxiety and Depression Association of America', 'link': 'https://adaa.org/', 'phone': '1-240-485-1001'},
        {'text': 'Deep breathing exercises', 'link': 'https://www.anxietycanada.com/learn-about-anxiety/relaxation'},
        {'text': 'Mindfulness-Based Stress Reduction', 'link': 'https://www.umassmed.edu/cfm/'}
    ],
    'Bipolar Disorder': [
        {'text': 'Depression and Bipolar Support Alliance', 'link': 'https://www.dbsalliance.org/', 'phone': '1-800-826-3632'},
        {'text': 'Mood tracking apps', 'link': 'https://www.daylio.net/'},
        {'text': 'Structured daily routines', 'link': 'https://www.nami.org/About-Mental-Illness/Mental-Health-Conditions/Bipolar-Disorder'}
    ],
    'PTSD': [
        {'text': 'National Center for PTSD', 'link': 'https://www.ptsd.va.gov/', 'phone': '1-800-273-8255'},
        {'text': 'Grounding techniques', 'link': 'https://www.ptsduk.org/grounding-techniques/'},
        {'text': 'Trauma-focused therapy', 'link': 'https://www.apa.org/ptsd-guideline/treatments'}
    ],
    'OCD': [
        {'text': 'International OCD Foundation', 'link': 'https://iocdf.org/', 'phone': '1-617-973-5801'},
        {'text': 'Exposure and Response Prevention therapy', 'link': 'https://iocdf.org/about-ocd/ocd-treatment/'},
        {'text': 'Mindfulness for OCD', 'link': 'https://www.mindful.org/using-mindfulness-for-ocd/'}
    ],
    'ADHD': [
        {'text': 'CHADD (Children and Adults with ADHD)', 'link': 'https://chadd.org/', 'phone': '1-301-306-7070'},
        {'text': 'Organizational tools and apps', 'link': 'https://www.additudemag.com/adhd-apps-tools/'},
        {'text': 'Behavioral therapy for ADHD', 'link': 'https://www.cdc.gov/ncbddd/adhd/treatment.html'}
    ],
    'Schizophrenia': [
        {'text': 'National Alliance on Mental Illness', 'link': 'https://www.nami.org/', 'phone': '1-800-950-6264'},
        {'text': 'Antipsychotic medication management', 'link': 'https://www.nimh.nih.gov/health/topics/schizophrenia'},
        {'text': 'Cognitive Behavioral Therapy for psychosis', 'link': 'https://www.nami.org/About-Mental-Illness/Mental-Health-Conditions/Schizophrenia'}
    ],
    'Eating Disorder': [
        {'text': 'National Eating Disorders Association', 'link': 'https://www.nationaleatingdisorders.org/', 'phone': '1-800-931-2237'},
        {'text': 'Nutritional counseling', 'link': 'https://www.nationaleatingdisorders.org/help-support'},
        {'text': 'Cognitive Behavioral Therapy for eating disorders', 'link': 'https://www.apa.org/topics/eating-disorders/treatment'}
    ],
    'Personality Disorder': [
        {'text': 'Mental Health America', 'link': 'https://www.mhanational.org/', 'phone': '1-800-969-6642'},
        {'text': 'Dialectical Behavior Therapy', 'link': 'https://www.psychologytoday.com/us/therapy-types/dialectical-behavior-therapy'},
        {'text': 'Support groups for personality disorders', 'link': 'https://www.nami.org/Support-Education/Support-Groups'}
    ],
    'Healthy Mood': [
        {'text': 'Mental Health America', 'link': 'https://www.mhanational.org/', 'phone': '1-800-969-6642'},
        {'text': 'Daily gratitude journaling', 'link': 'https://greatergood.berkeley.edu/article/item/how_gratitude_changes_you_and_your_brain'},
        {'text': 'Preventive mental health strategies', 'link': 'https://www.mentalhealth.org.uk/'}
    ]
}

COLORS = {
    'Depression': '#0077b6',
    'Anxiety': '#023e8a',
    'Bipolar Disorder': '#48cae4',
    'PTSD': '#0096c7',
    'OCD': '#00b4d8',
    'ADHD': '#90e0ef',
    'Schizophrenia': '#03045e',
    'Eating Disorder': '#caf0f8',
    'Personality Disorder': '#ade8f4',
    'Healthy Mood': '#e6f0fa'
}

try:
    logger.info("Loading text analysis model...")
    text_classifier = pipeline("text-classification", model="SamLowe/roberta-base-go_emotions", top_k=None)
    logger.info("Text analysis model loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load text model: {str(e)}")
    text_classifier = None

try:
    logger.info("Loading image analysis model...")
    image_model = AutoModelForImageClassification.from_pretrained("trpakov/vit-face-expression")
    image_processor = AutoImageProcessor.from_pretrained("trpakov/vit-face-expression")
    logger.info("Image analysis model loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load image model: {str(e)}")
    image_model = None
    image_processor = None

def generate_radar_chart(scores):
    labels = DISORDERS
    values = [scores.get(disorder, 0) * 100 for disorder in labels]
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    values += values[:1]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
    ax.fill(angles, values, color='#0077b6', alpha=0.25)
    ax.plot(angles, values, color='#0077b6', linewidth=2)
    ax.set_yticklabels([])
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, color='white', fontsize=10)
    ax.set_facecolor('#1c2526')
    fig.set_facecolor('#0a0a0a')

    buf = io.BytesIO()
    plt.savefig(buf, format='png', transparent=True, bbox_inches='tight')
    buf.seek(0)
    chart_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    plt.close(fig)
    return chart_base64

def process_text(text):
    if not text or not text.strip():
        return None, "Text input is empty or invalid"
    if not text_classifier:
        return None, "Text analysis model not available"
    try:
        results = text_classifier(text)[0]
        scores = {disorder: 0.0 for disorder in DISORDERS}
        for res in results:
            label = res['label']
            if label in CONDITION_MAPPINGS:
                for disorder, weight in CONDITION_MAPPINGS[label].items():
                    scores[disorder] += res['score'] * weight

        # Apply softmax to normalize scores
        values = np.array(list(scores.values()))
        exp_values = np.exp(values - np.max(values))  # Avoid overflow
        softmax_scores = exp_values / exp_values.sum()
        normalized_scores = {disorder: float(score) for disorder, score in zip(DISORDERS, softmax_scores)}

        # Ensure at least one score is significant
        if max(normalized_scores.values()) < 0.1:
            normalized_scores['Healthy Mood'] = max(normalized_scores['Healthy Mood'], 0.5)

        top_condition = max(normalized_scores, key=normalized_scores.get)
        top_score = normalized_scores[top_condition]

        radar_chart = generate_radar_chart(normalized_scores)
        return {
            'top_condition': top_condition,
            'top_score': top_score,
            'condition_scores': normalized_scores,
            'content': text,
            'radar_chart': radar_chart,
            'colors': COLORS,
            'remedies': REMEDIES.get(top_condition, []),
            'input_type': 'text'
        }, None
    except Exception as e:
        logger.error(f"Text processing error: {str(e)}")
        return None, str(e)

def process_image(image_file):
    if not image_file:
        return None, "No image provided"
    if not image_model or not image_processor:
        return None, "Image analysis model not available"
    try:
        image = Image.open(image_file).convert('RGB')
        inputs = image_processor(images=image, return_tensors="pt")
        
        with torch.no_grad():
            outputs = image_model(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1)
        
        labels = image_model.config.id2label
        scores = {disorder: 0.0 for disorder in DISORDERS}
        
        # Expanded mapping for ViT labels
        image_mappings = {
            'sad': {'Depression': 0.6, 'Eating Disorder': 0.3, 'PTSD': 0.1},
            'angry': {'Anxiety': 0.5, 'Personality Disorder': 0.3, 'Bipolar Disorder': 0.2},
            'fearful': {'PTSD': 0.6, 'Anxiety': 0.3, 'Schizophrenia': 0.1},
            'surprise': {'Bipolar Disorder': 0.5, 'ADHD': 0.3, 'Healthy Mood': 0.2},
            'disgust': {'OCD': 0.5, 'Eating Disorder': 0.3, 'PTSD': 0.2},
            'neutral': {'Healthy Mood': 0.7, 'Depression': 0.2, 'Anxiety': 0.1},
            'happy': {'Healthy Mood': 0.8, 'Bipolar Disorder': 0.2}
        }

        for i, prob in enumerate(probs[0]):
            label = labels[i].lower()
            if label in image_mappings:
                for disorder, weight in image_mappings[label].items():
                    scores[disorder] += prob.item() * weight

        # Apply softmax to normalize scores
        values = np.array(list(scores.values()))
        exp_values = np.exp(values - np.max(values))
        softmax_scores = exp_values / exp_values.sum()
        normalized_scores = {disorder: float(score) for disorder, score in zip(DISORDERS, softmax_scores)}

        # Ensure at least one score is significant
        if max(normalized_scores.values()) < 0.1:
            normalized_scores['Healthy Mood'] = max(normalized_scores['Healthy Mood'], 0.5)

        top_condition = max(normalized_scores, key=normalized_scores.get)
        top_score = normalized_scores[top_condition]
        
        buffered = io.BytesIO()
        image.save(buffered, format="JPEG")
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        radar_chart = generate_radar_chart(normalized_scores)
        return {
            'top_condition': top_condition,
            'top_score': top_score,
            'condition_scores': normalized_scores,
            'content': img_base64,
            'radar_chart': radar_chart,
            'colors': COLORS,
            'remedies': REMEDIES.get(top_condition, []),
            'input_type': 'image'
        }, None
    except Exception as e:
        logger.error(f"Image processing error: {str(e)}")
        return None, str(e)

def analyze_symptoms(answers):
    try:
        if not answers or len(answers) != 6:
            return {'error': 'Incomplete or invalid answers'}
        
        symptom_scores = {disorder: 0.0 for disorder in DISORDERS}
        
        if answers[0].lower() == 'yes':  # Persistent sadness
            symptom_scores['Depression'] += 0.5
            symptom_scores['Bipolar Disorder'] += 0.3
            symptom_scores['Eating Disorder'] += 0.2
        if answers[1].lower() == 'yes':  # Excessive worry
            symptom_scores['Anxiety'] += 0.5
            symptom_scores['PTSD'] += 0.3
            symptom_scores['OCD'] += 0.2
        if answers[2].lower() == 'yes':  # Sleep disturbances
            symptom_scores['Depression'] += 0.3
            symptom_scores['Anxiety'] += 0.3
            symptom_scores['Bipolar Disorder'] += 0.2
            symptom_scores['PTSD'] += 0.2
        if answers[3].lower() == 'yes':  # Fatigue
            symptom_scores['Depression'] += 0.3
            symptom_scores['Eating Disorder'] += 0.3
            symptom_scores['Healthy Mood'] -= 0.2
        if answers[4].lower() == 'yes':  # Intrusive thoughts
            symptom_scores['OCD'] += 0.5
            symptom_scores['PTSD'] += 0.3
            symptom_scores['Schizophrenia'] += 0.3
        if answers[5].lower() == 'yes':  # Difficulty focusing
            symptom_scores['ADHD'] += 0.5
            symptom_scores['Personality Disorder'] += 0.3
            symptom_scores['Schizophrenia'] += 0.2
        
        # Boost Healthy Mood if few symptoms
        yes_count = sum(1 for ans in answers if ans.lower() == 'yes')
        if yes_count <= 1:
            symptom_scores['Healthy Mood'] = 0.8
        elif yes_count <= 2:
            symptom_scores['Healthy Mood'] = 0.4

        # Apply softmax to normalize scores
        values = np.array(list(symptom_scores.values()))
        exp_values = np.exp(values - np.max(values))
        softmax_scores = exp_values / exp_values.sum()
        normalized_scores = {disorder: float(score) for disorder, score in zip(DISORDERS, softmax_scores)}

        top_condition = max(normalized_scores, key=normalized_scores.get)
        top_score = normalized_scores[top_condition]
        
        if top_score < 0.2 and top_condition != 'Healthy Mood':
            return {
                'message': 'Your symptoms are inconclusive.',
                'recommendation': 'Monitor your symptoms and consult a professional if they persist.',
                'top_condition': None
            }
        
        return {
            'message': f'Your responses suggest a potential for {top_condition}.' if top_condition != 'Healthy Mood' else 'Your responses indicate a healthy mood.',
            'recommendation': 'Consult a mental health professional for a detailed assessment.' if top_condition != 'Healthy Mood' else 'Continue maintaining your mental well-being with regular self-care.',
            'top_condition': top_condition,
            'colors': COLORS
        }
    except Exception as e:
        logger.error(f"Symptom analysis error: {str(e)}")
        return {'error': str(e)}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/disorders')
def disorders():
    return render_template('disorders.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    try:
        return send_from_directory(STATIC_DIR, filename)
    except FileNotFoundError:
        logger.warning(f"File not found: {filename}")
        return jsonify({'error': 'File not found'}), 404

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'text' in request.form and request.form['text'].strip():
            result, error = process_text(request.form['text'])
        elif 'image' in request.files and request.files['image']:
            result, error = process_image(request.files['image'])
        else:
            return jsonify({'error': 'No valid text or image provided'}), 400
        
        if error:
            return jsonify({'error': error}), 500
        return jsonify(result)
    except Exception as e:
        logger.error(f"Analysis endpoint error: {str(e)}")
        return jsonify({'error': f"Error processing request: {str(e)}"}), 500

@app.route('/symptom_check', methods=['POST'])
def symptom_check():
    try:
        data = request.get_json()
        if not data or 'answers' not in data:
            return jsonify({'error': 'No answers provided'}), 400
        
        result = analyze_symptoms(data['answers'])
        if 'error' in result:
            return jsonify(result), 400
        return jsonify(result)
    except Exception as e:
        logger.error(f"Symptom check endpoint error: {str(e)}")
        return jsonify({'error': f"Error processing symptoms: {str(e)}"}), 500

if __name__ == '__main__':
    if not os.path.exists(STATIC_DIR):
        logger.error(f"Static directory not found: {STATIC_DIR}")
        raise FileNotFoundError(f"Static directory not found: {STATIC_DIR}")
    if not os.path.exists(TEMPLATES_DIR):
        logger.error(f"Templates directory not found: {TEMPLATES_DIR}")
        raise FileNotFoundError(f"Templates directory not found: {TEMPLATES_DIR}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)