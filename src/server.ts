const express = require('express');
const app = express();

app.get('/battery_status', (req, res) => {
    