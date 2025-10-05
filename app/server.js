// server.js

// 1. Importar las librerías necesarias
const express = require('express');
const neo4j = require('neo4j-driver');
const cors = require('cors');

// 2. Configuración de la aplicación
const app = express();
const PORT = 3000; // El famoso puerto 3000

// Habilitar CORS para permitir peticiones desde tu archivo HTML
app.use(cors());

// Servir archivos estáticos (index.html, assets, etc.) desde este directorio
app.use(express.static(__dirname));

// 3. Configuración de la conexión a Neo4j
// ¡¡IMPORTANTE!! Cambia 'password' por la contraseña de tu base de datos Neo4j.
const driver = neo4j.driver(
  'neo4j://localhost', // Dirección de tu base de datos Neo4j
  neo4j.auth.basic('neo4j', 'neo4j_password') // Usuario y contraseña
);

// 4. Definir el endpoint (la URL que el frontend va a llamar)
app.get('/api/graph-data', async (req, res) => {
  console.log('Petición recibida en /api/graph-data');
  const session = driver.session();

  try {
    // Esta consulta obtiene todos los nodos y sus relaciones
    const result = await session.run(
      'MATCH (n)-[r]-(m) RETURN n, r, m'
    );

    // 5. Transformar los datos al formato que D3.js necesita { nodes: [], links: [] }
    const nodes = new Map();
    const links = [];

    result.records.forEach(record => {
      const node1 = record.get('n');
      const node2 = record.get('m');
      const relationship = record.get('r');

      // Añadir nodos (usando un Map para evitar duplicados)
      if (!nodes.has(node1.elementId)) {
        nodes.set(node1.elementId, {
          id: node1.elementId,
          name: node1.properties.name || 'Sin Nombre',
          group: node1.labels[0] || 'Desconocido',
          description: node1.properties.description || 'No description.'
        });
      }
      if (!nodes.has(node2.elementId)) {
        nodes.set(node2.elementId, {
          id: node2.elementId,
          name: node2.properties.name || 'Sin Nombre',
          group: node2.labels[0] || 'Desconocido',
          description: node2.properties.description || 'No description.'
        });
      }

      // Añadir enlaces
      links.push({
        source: relationship.startNodeElementId,
        target: relationship.endNodeElementId,
        type: relationship.type
      });
    });
    
    // Convertir el Map de nodos a un array
    const uniqueNodes = Array.from(nodes.values());

    console.log(`Enviando ${uniqueNodes.length} nodos y ${links.length} enlaces.`);
    res.json({ nodes: uniqueNodes, links });

  } catch (error) {
    console.error('Error al consultar Neo4j:', error);
    res.status(500).json({ error: 'No se pudo obtener la información del grafo.' });
  } finally {
    await session.close();
  }
});

// 6. Iniciar el servidor para que empiece a escuchar peticiones
app.listen(PORT, () => {
  console.log(`Servidor escuchando en http://localhost:${PORT}`);
  console.log('Ahora puedes abrir tu archivo HTML en el navegador.');
});

