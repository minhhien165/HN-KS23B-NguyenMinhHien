# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import timedelta

# ===== Loại phòng =====
class HotelRoomType(models.Model):
    _name = 'hotel.room.type'
    _description = 'Loại phòng'

    name = fields.Char(required=True)
    code = fields.Char()


# ===== Dịch vụ =====
class HotelService(models.Model):
    _name = 'hotel.service'
    _description = 'Dịch vụ'

    name = fields.Char(required=True)
    price = fields.Integer()

    _sql_constraints = [
        ('price_positive', 'CHECK(price > 0)', 'Giá dịch vụ phải lớn hơn 0')
    ]


# ===== Khách hàng =====
class HotelCustomer(models.Model):
    _name = 'hotel.customer'
    _description = 'Khách hàng'
    _order = 'name'

    name = fields.Char(required=True)
    identity_card = fields.Char()
    phone = fields.Char()

    _sql_constraints = [
        ('identity_unique', 'UNIQUE(identity_card)', 'CMND/CCCD đã tồn tại')
    ]


# ===== Phòng =====
class HotelRoom(models.Model):
    _name = 'hotel.room'
    _description = 'Phòng khách sạn'

    name = fields.Char(required=True)
    floor = fields.Integer()
    price_per_night = fields.Integer(required=True)

    status = fields.Selection([
        ('available', 'Trống'),
        ('occupied', 'Đang ở'),
        ('maintenance', 'Bảo trì'),
    ], default='available')

    type_id = fields.Many2one('hotel.room.type')

    _sql_constraints = [
        ('room_unique', 'UNIQUE(name)', 'Số phòng đã tồn tại'),
        ('price_positive', 'CHECK(price_per_night > 0)', 'Giá phòng phải > 0')
    ]


# ===== Booking =====
class HotelBooking(models.Model):
    _name = 'hotel.booking'
    _description = 'Phiếu đặt phòng'

    code = fields.Char()
    check_in = fields.Date(default=fields.Date.today)
    check_out = fields.Date()
    duration = fields.Integer(compute='_compute_duration', store=True)
    total_amount = fields.Integer(compute='_compute_total', store=True)

    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('done', 'Hoàn thành')
    ], default='draft')

    customer_id = fields.Many2one('hotel.customer', required=True)
    room_id = fields.Many2one('hotel.room', required=True)
    service_ids = fields.Many2many('hotel.service')

    @api.depends('check_in', 'check_out')
    def _compute_duration(self):
        for r in self:
            if r.check_in and r.check_out:
                r.duration = (r.check_out - r.check_in).days
            else:
                r.duration = 0

    @api.depends('duration', 'room_id', 'service_ids')
    def _compute_total(self):
        for r in self:
            room_total = 0
            if r.room_id and r.duration > 0:
                room_total = r.room_id.price_per_night * r.duration

            service_total = sum(r.service_ids.mapped('price'))
            r.total_amount = room_total + service_total


    @api.onchange('room_id')
    def _onchange_room(self):
        if self.room_id and self.room_id.status == 'maintenance':
            return {
                'warning': {
                    'title': 'Cảnh báo',
                    'message': 'Phòng này đang bảo trì, vui lòng chọn phòng khác!'
                }
            }

    @api.onchange('check_in')
    def _onchange_check_in(self):
        if self.check_in:
            self.check_out = self.check_in + timedelta(days=1)

    @api.depends('check_in', 'check_out')
    def _compute_duration(self):
        for r in self:
            if r.check_in and r.check_out and r.check_out > r.check_in:
                r.duration = (r.check_out - r.check_in).days
            else:
                r.duration = 0

    @api.constrains('room_id')
    def _check_room_status(self):
        for r in self:
            if r.room_id.status == 'occupied':
                raise ValidationError('Phòng này đang có khách ở!')
