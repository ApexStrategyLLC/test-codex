<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\Model;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\Model\ListModel;

/**
 * Model to list petition signatures.
 */
class SignaturesModel extends ListModel
{
    protected function getListQuery()
    {
        $db = $this->getDatabase();
        $query = $db->getQuery(true)
            ->select([
                's.id',
                's.name',
                's.email',
                's.address',
                's.city',
                's.zip',
                's.message',
                's.created',
                'r.name AS recipient_name',
                'r.chamber',
                'r.district'
            ])
            ->from($db->quoteName('#__mipetition_signatures', 's'))
            ->leftJoin($db->quoteName('#__mipetition_recipients', 'r') . ' ON s.recipient_id = r.id')
            ->order($db->quoteName('s.created') . ' DESC');

        return $query;
    }
}
