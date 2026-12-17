"""API de contratos SENA - Flask + MongoDB Atlas."""

from flask import Flask, jsonify
from pymongo import MongoClient
from bson import ObjectId
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Constantes
MONGO_URI = os.getenv("MONGO_URI")
NOMBRE_BASE_DATOS = "CONTRATOS_SENA_YANI"
NOMBRE_COLECCION = "CONTRATOS_SOLARTE"
CIUDAD_POPAYAN = "Popayán"
ESTADO_EN_EJECUCION = "En ejecución"

# Conexión a MongoDB
cliente_mongo = MongoClient(MONGO_URI)
base_datos = cliente_mongo[NOMBRE_BASE_DATOS]
coleccion_contratos = base_datos[NOMBRE_COLECCION]

app = Flask(__name__)

def convertir_objectid(documento):
    """Convierte ObjectId a string para poder retornarlo en JSON."""
    if "_id" in documento and isinstance(documento["_id"], ObjectId):
        documento["_id"] = str(documento["_id"])
    return documento

@app.route("/")
def inicio():
    """Ruta de inicio que confirma que la API funciona."""
    return jsonify({"mensaje": "API Contratos SENA funcionando"})

@app.route("/api/cantidadContratosPopayan", methods=["GET"])
def obtener_cantidad_popayan():
    """Retorna la cantidad de contratos de Popayán."""
    cantidad_popayan = coleccion_contratos.count_documents({"Ciudad": CIUDAD_POPAYAN})
    return jsonify({"ciudad": CIUDAD_POPAYAN, "cantidad_contratos": cantidad_popayan})

@app.route("/api/cantidadContratosPorCiudad", methods=["GET"])
def obtener_cantidad_por_ciudad():
    """Retorna la cantidad de contratos agrupados por ciudad."""
    pipeline_agregacion = [
        {"$group": {"_id": "$Ciudad", "cantidad_contratos": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    resultado = list(coleccion_contratos.aggregate(pipeline_agregacion))
    return jsonify(resultado)

@app.route("/api/tiposContrato", methods=["GET"])
def obtener_tipos_contrato():
    """Retorna los tipos de contrato únicos."""
    tipos_contrato = coleccion_contratos.distinct("Tipo de Contrato")
    return jsonify({"tipos_contrato": tipos_contrato})

@app.route("/api/estadosContrato", methods=["GET"])
def obtener_estados_contrato():
    """Retorna los estados de contrato únicos."""
    estados_contrato = coleccion_contratos.distinct("Estado Contrato")
    return jsonify({"estados_contrato": estados_contrato})

@app.route("/api/contratoMayorValor", methods=["GET"])
def obtener_contrato_mayor_valor():
    """Retorna todos los datos del contrato con mayor valor."""
    pipeline_agregacion = [
        {"$addFields": {"valor_numerico": {"$toDouble": "$Valor del Contrato"}}},
        {"$sort": {"valor_numerico": -1}},
        {"$limit": 1}
    ]
    resultado = list(coleccion_contratos.aggregate(pipeline_agregacion))
    if resultado:
        resultado[0] = convertir_objectid(resultado[0])
        resultado[0].pop("valor_numerico", None)
        return jsonify(resultado[0])
    return jsonify({"mensaje": "No hay contratos"}), 404

@app.route("/api/cantidadPorTipoContrato", methods=["GET"])
def obtener_cantidad_por_tipo():
    """Retorna la cantidad de contratos por tipo de contrato."""
    pipeline_agregacion = [
        {"$group": {"_id": "$Tipo de Contrato", "cantidad_contratos": {"$sum": 1}}},
        {"$sort": {"cantidad_contratos": -1}}
    ]
    resultado = list(coleccion_contratos.aggregate(pipeline_agregacion))
    return jsonify(resultado)

@app.route("/api/contratistasEjecucionPopayan", methods=["GET"])
def obtener_contratistas_ejecucion_popayan():
    """Retorna contratistas y valor de contratos en ejecución de Popayán."""
    pipeline_agregacion = [
        {"$match": {"Estado Contrato": ESTADO_EN_EJECUCION, "Ciudad": CIUDAD_POPAYAN}},
        {"$project": {
            "_id": 0,
            "contratista": "$Proveedor Adjudicado",
            "valor_contrato": "$Valor del Contrato",
            "ciudad": "$Ciudad",
            "estado": "$Estado Contrato"
        }}
    ]
    resultado = list(coleccion_contratos.aggregate(pipeline_agregacion))
    return jsonify(resultado)

if __name__ == "__main__":
    app.run(debug=True)